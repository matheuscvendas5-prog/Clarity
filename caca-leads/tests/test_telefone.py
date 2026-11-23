import pytest

from planilha import normalizar_telefone, whatsapp


@pytest.mark.parametrize("entrada,esperado", [
    ("(12) 99129-6716", "5512991296716"),
    ("+55 12 99129-6716", "5512991296716"),
    ("012 99129-6716", "5512991296716"),
    ("99129-6716", "5512991296716"),      # sem DDD: usa o padrão 12
    ("(12) 3921-0000", "551239210000"),
    ("3921-0000", "551239210000"),
    ("123", ""),
    ("", ""),
    (None, ""),
])
def test_normalizar(entrada, esperado):
    assert normalizar_telefone(entrada, "12") == esperado


@pytest.mark.parametrize("entrada,esperado", [
    ("(12) 99129-6716", "https://wa.me/5512991296716"),
    ("(11) 98765-4321", "https://wa.me/5511987654321"),
    ("(12) 3921-0000", "fixo"),
    ("(12) 8921-0000", "fixo"),           # 8 dígitos: não é celular atual
    ("", ""),
])
def test_whatsapp(entrada, esperado):
    assert whatsapp(entrada, "12") == esperado
