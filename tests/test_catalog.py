from collections import Counter

import httpx
import pytest
import respx

from dataestur import DatasetNotFoundError
from dataestur.catalog import SPEC_URL


def test_bundled_catalog(client):
    catalog = client.catalog
    assert len(catalog) == 124
    assert Counter(d.frequency for d in catalog) == {"monthly": 103, "annual": 18, "none": 3}
    assert Counter(d.format for d in catalog) == {"xlsx": 89, "csv": 35}


def test_frontur_spec(client):
    ds = client.catalog.get("FRONTUR")
    assert ds.path == "FRONTUR_DL"
    assert ds.frequency == "monthly"
    assert ds.available_from == "2015-10"
    assert ds.category == "VIAJES Y OCIO - VIAJES"
    ccaa = ds.param("CCAA de destino")
    assert ccaa.kwarg == "ccaa_de_destino"
    assert ccaa.default == "Todos"
    assert "Todos" in ccaa.options


def test_get_is_flexible(client):
    assert client.catalog.get("frontur_dl").id == "FRONTUR"
    assert "FRONTUR_DL" in client.catalog


def test_unknown_dataset_suggests(client):
    with pytest.raises(DatasetNotFoundError, match="FRONTUR"):
        client.catalog.get("FRONTURR")


def test_required_filters(client):
    ds = client.catalog.get("IPC_CCAA")
    assert [p.name for p in ds.filters if p.required] == ["CCAA"]


def test_refresh(client):
    spec = {"info": {"version": "9"}, "paths": {"/NEW_DL": {"get": {"summary": "New"}}}}
    with respx.mock:
        respx.get(SPEC_URL).mock(return_value=httpx.Response(200, json=spec))
        client.catalog.refresh()
    assert len(client.catalog) == 1
    assert client.catalog.get("NEW").frequency == "none"
