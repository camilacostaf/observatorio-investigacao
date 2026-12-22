"""O que é igual para todos os coletores: formato, regras e arquivos brutos."""

import csv
import re
import ssl
from datetime import date
from pathlib import Path

import certifi
import httpx

IDENTIFICACAO = (
    "observatorio-investigacao/0.1 "
    "(+https://github.com/camilacostaf/observatorio-investigacao)"
)
PAUSA_SEGUNDOS = 2

CAMPOS = [
    "id", "titulo", "instituicao", "unidade", "cidade", "vinculo", "area",
    "grau_exigido", "data_abertura", "prazo", "link_oficial", "fonte",
    "primeira_vez_visto", "ultima_vez_visto",
]
OBRIGATORIOS = ["id", "titulo", "link_oficial", "fonte",
                "primeira_vez_visto", "ultima_vez_visto"]
DATAS = ["data_abertura", "prazo", "primeira_vez_visto", "ultima_vez_visto"]
VINCULOS = {"bolsa", "contrato", "docência", "outro", "a confirmar"}
MESES = ["jan", "fev", "mar", "abr", "mai", "jun",
         "jul", "ago", "set", "out", "nov", "dez"]
# Nos centros, os contratos misturam investigadores com gestores, técnicos e assistentes.
# Só os de investigação entram no observatório, incluindo os assistentes de investigação
# (mas não os assistentes técnicos ou administrativos).
DE_INVESTIGACAO = re.compile(
    r"investigador|researcher|assistentes? de investigação|research assistant|pós-?dout|post-?doc|doutorad[oa]|ph\.?d|scientist", re.I)
GRAUS = {"licenciatura", "mestrado", "doutoramento", "desconhecido"}


# Certificados públicos da entidade que serve muitas universidades. Alguns sites (como
# os do CECS e de Setúbal) esquecem de os enviar, e sem eles o Python não consegue
# confirmar que o site é verdadeiro. A verificação continua ligada. Válidos até 31/12/2039.
CERTIFICADOS_GEANT = [Path(__file__).parent / nome
                      for nome in ("geant-tls-rsa-1.pem", "geant-tls-ecc-1.pem")]


def criar_cliente():
    seguranca = ssl.create_default_context(cafile=certifi.where())
    for certificado in CERTIFICADOS_GEANT:
        seguranca.load_verify_locations(certificado)
    return httpx.Client(
        headers={"User-Agent": IDENTIFICACAO}, timeout=30, follow_redirects=True,
        verify=seguranca)


def limpar(texto):
    """Troca quebras de linha e espaços repetidos por um espaço só."""
    return " ".join((texto or "").split())


def pagina_inesperada(fonte, html):
    """Erro que diz o que o site respondeu, para se poder investigar pelo registro."""
    titulo = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    titulo = limpar(titulo.group(1))[:80] if titulo else "sem título"
    return ValueError(f"{fonte}: a página não tem o que esperávamos. Verificar o site. "
                      f"(título: {titulo!r}, {len(html)} caracteres)")


def ler_data(texto):
    """"12 de Novembro de 2026" ou "30 Outubro 2026" vira AAAA-MM-DD."""
    dia, mes, ano = texto.lower().replace(" de ", " ").split()
    return date(int(ano), MESES.index(mes[:3]) + 1, int(dia)).isoformat()


def validar(vaga):
    """Interrompe se a vaga não seguir o formato comum."""
    if list(vaga) != CAMPOS:
        raise ValueError(f"Campos diferentes do formato comum: {list(vaga)}")
    for campo in OBRIGATORIOS:
        if not vaga[campo]:
            raise ValueError(f"{vaga['id']}: falta o campo {campo}")
    if vaga["vinculo"] not in VINCULOS:
        raise ValueError(f"{vaga['id']}: vínculo desconhecido: {vaga['vinculo']}")
    if vaga["grau_exigido"] not in GRAUS:
        raise ValueError(f"{vaga['id']}: grau desconhecido: {vaga['grau_exigido']}")
    for campo in DATAS:
        texto = vaga[campo]
        # Data vazia é permitida: melhor vazia do que inventada.
        if texto and date.fromisoformat(texto).isoformat() != texto:
            raise ValueError(f"{vaga['id']}: {campo} fora do formato: {texto}")


def gravar_csv(vagas, caminho):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig faz o Excel mostrar os acentos corretamente
    with caminho.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS)
        escritor.writeheader()
        escritor.writerows(vagas)


def ler_csv(caminho):
    with caminho.open(newline="", encoding="utf-8-sig") as arquivo:
        return list(csv.DictReader(arquivo))
