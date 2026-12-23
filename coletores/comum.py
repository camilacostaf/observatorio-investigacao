"""O que é igual para todos os coletores: formato, regras e arquivos brutos."""

import csv
import re
import ssl
import threading
import time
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
MESES_EM_INGLES = ["jan", "feb", "mar", "apr", "may", "jun",
                   "jul", "aug", "sep", "oct", "nov", "dec"]
_MES = rf"(?P<{{0}}>{'|'.join(MESES_EM_INGLES)})[a-z]*\.?"
# "14/12/2026", "30 November 2026", "15 Dec. 2026", "October 29, 2026", "November 30 th , 2026"
DATA_EM_INGLES = re.compile(
    r"\b(?:(?P<d1>\d{1,2})/(?P<m1>\d{1,2})/(?P<a1>\d{4})"
    rf"|(?P<d2>\d{{1,2}}) {_MES.format('m2')} (?P<a2>\d{{4}})"
    rf"|{_MES.format('m3')} (?P<d3>\d{{1,2}}) ?(?:st|nd|rd|th)? ?, ?(?P<a3>\d{{4}}))\b", re.I)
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


class Rodizio:
    """Garante a pausa entre pedidos ao mesmo site, mesmo com vários coletores ao mesmo tempo.

    Cada coletor já faz as suas pausas. Isto protege os sites que dois coletores visitam,
    como o da Universidade de Évora.
    """

    def __init__(self, pausa=PAUSA_SEGUNDOS, relogio=time.monotonic, dormir=time.sleep):
        self.pausa, self.relogio, self.dormir = pausa, relogio, dormir
        self.tranca = threading.Lock()
        self.livre_em = {}  # site -> hora a partir da qual aceita outro pedido

    def esperar(self, pedido):
        with self.tranca:  # um coletor de cada vez marca a sua hora
            agora = self.relogio()
            vez = max(agora, self.livre_em.get(pedido.url.host, agora))
            self.livre_em[pedido.url.host] = vez + self.pausa
        if vez > agora:
            self.dormir(vez - agora)


RODIZIO = Rodizio()


def criar_cliente():
    seguranca = ssl.create_default_context(cafile=certifi.where())
    for certificado in CERTIFICADOS_GEANT:
        seguranca.load_verify_locations(certificado)
    return httpx.Client(
        headers={"User-Agent": IDENTIFICACAO}, timeout=30, follow_redirects=True,
        verify=seguranca, event_hooks={"request": [RODIZIO.esperar]})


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


def achar_datas_em_ingles(texto):
    """Devolve todas as datas do texto, pela ordem em que aparecem, em AAAA-MM-DD."""
    datas = []
    for achada in DATA_EM_INGLES.finditer(texto):
        dia, mes, ano = next(grupo for n in "123" if (
            grupo := achada.group(f"d{n}", f"m{n}", f"a{n}"))[0])
        mes = int(mes) if mes.isdigit() else MESES_EM_INGLES.index(mes[:3].lower()) + 1
        datas.append(date(int(ano), mes, int(dia)).isoformat())
    return datas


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
