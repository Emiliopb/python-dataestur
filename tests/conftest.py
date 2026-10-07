import io

import pandas as pd
import pytest
import respx

from dataestur import DataesturClient
from dataestur.client import DEFAULT_BASE_URL


@pytest.fixture
def client():
    with DataesturClient(max_retries=3, backoff=0) as c:
        yield c


@pytest.fixture
def api():
    with respx.mock(base_url=DEFAULT_BASE_URL, assert_all_called=False) as mock:
        yield mock


@pytest.fixture
def frontur_xlsx() -> bytes:
    df = pd.DataFrame(
        {
            "AÑO": [2025, 2025],
            "MES": [1, 2],
            "PAIS_RESIDENCIA": ["Alemania", "Francia"],
            "TIPO_VISITANTE": ["Turista", "Turista"],
            "CCAA_DESTINO": ["Canarias", "Cataluña"],
            "VISITANTES": [100, 200],
        }
    )
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    return buf.getvalue()


@pytest.fixture
def emisor_csv() -> bytes:
    text = (
        "AÑO;MES;CCAA_ORIGEN;PAIS_DESTINO;TURISTAS;ESTANCIA_MEDIA\n"
        "2026;1;Andalucía;Argentina;1018,0;18,4\n"
        "2026;2;Cataluña;Francia;2500,5;3,2\n"
    )
    return text.encode("latin-1")
