import pandas as pd

from dataestur.parsing import read_table, slugify, tidy


def test_slugify():
    assert slugify("CCAA de destino") == "ccaa_de_destino"
    assert slugify("desde (año)") == "desde_ano"
    assert slugify("AÑO", keep_enye=True) == "año"
    assert slugify("MENCIONES_RRSS_%") == "menciones_rrss_pct"
    assert slugify("Fibra (FTTH)") == "fibra_ftth"


def test_read_xlsx(frontur_xlsx):
    df = read_table(frontur_xlsx)
    assert list(df.columns) == [
        "AÑO",
        "MES",
        "PAIS_RESIDENCIA",
        "TIPO_VISITANTE",
        "CCAA_DESTINO",
        "VISITANTES",
    ]
    assert df["VISITANTES"].dtype.kind == "i"


def test_read_csv_latin1_semicolon_decimal_comma(emisor_csv):
    df = read_table(emisor_csv)
    assert list(df.columns[:2]) == ["AÑO", "MES"]
    assert df.loc[0, "CCAA_ORIGEN"] == "Andalucía"
    assert df["TURISTAS"].dtype.kind == "f"
    assert df.loc[1, "TURISTAS"] == 2500.5


def test_read_csv_utf8():
    df = read_table("AÑO;CCAA\n2024;Cataluña\n".encode())
    assert df.loc[0, "CCAA"] == "Cataluña"


def test_read_empty():
    assert read_table(b"").empty


def test_tidy_adds_fecha(emisor_csv):
    df = tidy(read_table(emisor_csv))
    assert list(df.columns) == [
        "fecha",
        "año",
        "mes",
        "ccaa_origen",
        "pais_destino",
        "turistas",
        "estancia_media",
    ]
    assert df.loc[1, "fecha"] == pd.Timestamp("2026-02-01")


def test_tidy_annual_has_no_fecha():
    df = tidy(pd.DataFrame({"AÑO": [2024], "NUMERO_EMPRESAS": [5]}))
    assert list(df.columns) == ["año", "numero_empresas"]


def test_tidy_deduplicates_columns():
    df = tidy(pd.DataFrame([[1, 2]], columns=["A B", "A-B"]))
    assert list(df.columns) == ["a_b", "a_b_"]
