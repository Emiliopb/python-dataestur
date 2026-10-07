from datetime import date

import httpx
import pytest

from dataestur import InvalidParameterError
from dataestur.datasets import parse_period


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2024-03", (2024, 3)),
        ("2024/3", (2024, 3)),
        ("2024", (2024, None)),
        (2024, (2024, None)),
        (date(2024, 5, 17), (2024, 5)),
    ],
)
def test_parse_period(value, expected):
    assert parse_period(value) == expected


@pytest.mark.parametrize("value", ["2024-13", "24-01", "march"])
def test_parse_period_invalid(value):
    with pytest.raises(InvalidParameterError):
        parse_period(value)


def test_monthly_dates(client):
    ds = client.datasets.get("FRONTUR")
    assert ds.build_params("2024-03", "2024-12") == {
        "desde (año)": 2024,
        "desde (mes)": 3,
        "hasta (año)": 2024,
        "hasta (mes)": 12,
    }
    assert ds.build_params("2024") == {"desde (año)": 2024}


def test_annual_dataset_ignores_month(client):
    ds = client.datasets.get("DIRCE_EMPRESAS_TURISMO")
    assert ds.frequency == "annual"
    assert ds.build_params("2022-05", "2023-01") == {"desde (año)": 2022, "hasta (año)": 2023}


def test_date_rules(client):
    ds = client.datasets.get("FRONTUR")
    with pytest.raises(InvalidParameterError, match="requires `start`"):
        ds.build_params(end="2024-01")
    with pytest.raises(InvalidParameterError, match="before start"):
        ds.build_params("2024-05", "2024-01")
    with pytest.raises(InvalidParameterError, match="no date filters"):
        client.datasets.get("ALOJAMIENTOS_RESTAURACION").build_params("2024")


def test_filters_by_kwarg_or_name(client):
    ds = client.datasets.get("FRONTUR")
    expected = {"CCAA de destino": "Canarias"}
    assert ds.build_params(ccaa_de_destino="Canarias") == expected
    assert ds.build_params(filters={"CCAA de destino": "Canarias"}) == expected


def test_filter_value_is_normalized(client):
    params = client.datasets.get("IPC_CCAA").build_params(ccaa="cataluna")
    assert params == {"CCAA": "Cataluña"}


def test_invalid_filter_value_suggests(client):
    with pytest.raises(InvalidParameterError, match="Comunidad de Madrid"):
        client.datasets.get("IPC_CCAA").build_params(ccaa="Madird")


def test_unknown_filter_suggests(client):
    with pytest.raises(InvalidParameterError, match="ccaa"):
        client.datasets.get("TURISMO_EMISOR_CCAA_PAIS").build_params(ccaa_origen="Canarias")


def test_dates_cannot_be_filters(client):
    with pytest.raises(InvalidParameterError, match="start/end"):
        client.datasets.get("FRONTUR").build_params(filters={"desde (año)": 2024})


def test_missing_required_filter(client):
    with pytest.raises(InvalidParameterError, match="requires a value for: CCAA"):
        client.datasets.get("IPC_CCAA").build_params("2025")


def test_metadata(client):
    ds = client.datasets.get("FRONTUR")
    assert list(ds.params["kwarg"]) == [
        "pais_de_residencia",
        "tipo_de_visitante",
        "ccaa_de_destino",
    ]
    assert "Canarias" in ds.options("ccaa_de_destino")
    assert "FRONTUR" in repr(ds)


def test_list_and_search(client):
    assert len(client.datasets.list()) == 124
    assert set(client.datasets.list(category="alojamientos")["category"]) <= {
        c for c in client.datasets.categories() if c.startswith("ALOJAMIENTOS")
    }
    assert "FRONTUR" in set(client.datasets.search("frontur")["id"])
    assert "EOH_PROV" in set(client.datasets.search("hotel provincia")["id"])


def test_download_xlsx(client, api, frontur_xlsx):
    route = api.get("/FRONTUR_DL").mock(return_value=httpx.Response(200, content=frontur_xlsx))
    df = client.datasets.get("FRONTUR").download("2025-01", "2025-02", ccaa_de_destino="Canarias")
    assert route.calls.last.request.url.params["CCAA de destino"] == "Canarias"
    assert list(df.columns[:3]) == ["fecha", "año", "mes"]
    assert df["visitantes"].sum() == 300


def test_download_raw_and_untidy(client, api, frontur_xlsx):
    api.get("/FRONTUR_DL").mock(return_value=httpx.Response(200, content=frontur_xlsx))
    ds = client.datasets.get("FRONTUR")
    assert ds.download(raw=True) == frontur_xlsx
    assert "AÑO" in ds.download(tidy=False).columns
