"""Tests against the real API. Run with: uv run pytest -m live"""

import pytest

from dataestur import DataesturClient, InvalidParameterError

pytestmark = pytest.mark.live


@pytest.fixture(scope="module")
def live():
    with DataesturClient() as c:
        yield c


def test_frontur_xlsx(live):
    df = live.datasets.get("FRONTUR").download("2025-01", "2025-01")
    assert len(df) == 342
    assert {"fecha", "año", "mes", "visitantes"} <= set(df.columns)


def test_dirce_csv(live):
    df = live.datasets.get("DIRCE_EMPRESAS_TURISMO").download(2023, 2023)
    assert len(df) > 0
    assert df["numero_empresas"].dtype.kind in "if"


def test_filter_csv_decimals(live):
    df = live.datasets.get("TURISMO_EMISOR_CCAA_PAIS").download(
        "2026-01", "2026-01", ccaa="Canarias"
    )
    assert set(df["ccaa_origen"]) == {"Canarias"}
    assert df["estancia_media"].dtype.kind == "f"


def test_server_parameter_error(live):
    with pytest.raises(InvalidParameterError, match="province"):
        live.datasets.get("IND_RENTABILIDAD_PROVINCIA").download("2026")


def test_spec_refresh(live):
    assert len(live.catalog.refresh()) >= 100
