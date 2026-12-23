"""Coleta todas as fontes e guarda no banco.

Para rodar, a partir da pasta do projeto:
    python coletar.py
    python coletar.py --teste   (visita os sites, mas não grava no histórico)
"""

import argparse
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

import banco
from coletores import (
    catolica_iep, cecs, ces, champalimaud, ciencias, diario_republica, fct, gimm, i3s, ics,
    ieeta, ihc, inesc_id, inesc_tec, iniav, ipatimup, ipma, iscte, iseg_rem, isep, leiria,
    lip, lisbon_public_law, lnec, lusofona, minho, nova_fcsh, nova_fct, nova_ims,
    politecnica_beja, politecnica_braganca,
    politecnica_castelo_branco, politecnica_cavado_ave, politecnica_coimbra,
    politecnica_guarda, politecnica_lisboa, politecnica_santarem,
    politecnica_santarem_docentes, politecnica_setubal, politecnica_viana, tecnico, uac,
    ubi, uevora, uevora_docentes, uevora_investigadores, ulisboa, utad)
from coletores.apply import ABERTA, COIMBRA, NOVA_FCSH, PORTO
from coletores.comum import gravar_csv, ler_csv
from coletores.fundacoes import gulbenkian, oriente
from coletores.minho_centros import ALGORITMI, CBMA, CIPSI, ICVS, JUSGOV, LAB2PT
from coletores.politecnica_porto import ESE, ESS
from coletores.ulisboa_faculdades import EDUCACAO, IGOT, LETRAS, MEDICINA, PSICOLOGIA

DADOS = Path(__file__).parent / "dados"
ESPERA_SEGUNDOS = 60  # antes de tentar de novo as fontes que falharam
DIAS_PARA_RECARREGAR = 7
AO_MESMO_TEMPO = 8  # fontes visitadas em paralelo; a pausa em cada site está em comum.py

# Fonte nova: acrescentar aqui. O nome curto vira o nome do arquivo bruto.
COLETORES = {
    "porto": PORTO,
    "coimbra": COIMBRA,
    "diario-republica": diario_republica,
    "fct": fct,
    "iscte": iscte.UNIVERSIDADE,
    "iscte-centros": iscte.CENTROS,
    "ihc": ihc,
    "minho": minho,
    "cecs": cecs,
    "ces": ces,
    "ics": ics,
    "algoritmi": ALGORITMI,
    "lab2pt": LAB2PT,
    "cbma": CBMA,
    "cipsi": CIPSI,
    "jusgov": JUSGOV,
    "icvs": ICVS,
    "ulisboa": ulisboa,
    "tecnico": tecnico,
    "nova-fct": nova_fct,
    "nova-ims": nova_ims,
    "utad": utad,
    "ubi": ubi,
    "uevora": uevora,
    "uevora-docentes": uevora_docentes,
    "uevora-investigadores": uevora_investigadores,
    "nova-fcsh-docentes": NOVA_FCSH,
    "uac": uac,
    "aberta": ABERTA,
    "leiria": leiria,
    "politecnica-lisboa": politecnica_lisboa,
    "politecnica-coimbra": politecnica_coimbra,
    "politecnica-braganca": politecnica_braganca,
    "politecnica-viana": politecnica_viana,
    "politecnica-setubal": politecnica_setubal,
    "politecnica-santarem": politecnica_santarem,
    "politecnica-castelo-branco": politecnica_castelo_branco,
    "politecnica-guarda": politecnica_guarda,
    "politecnica-cavado-ave": politecnica_cavado_ave,
    "inesc-tec": inesc_tec,
    "inesc-id": inesc_id,
    "i3s": i3s,
    "ipatimup": ipatimup,
    "gimm": gimm,
    "champalimaud": champalimaud,
    "ieeta": ieeta,
    "lip": lip,
    "ipma": ipma,
    "iniav": iniav,
    "lnec": lnec,
    # INSA (insa.py) e "la Caixa" (fundacoes.la_caixa) estão prontos, mas os sites recusam
    # o robô com erro 403. Só entram aqui com autorização.
    "lusofona": lusofona,
    "catolica-iep": catolica_iep,
    "gulbenkian": gulbenkian,
    "oriente": oriente,
    "letras": LETRAS,
    "educacao": EDUCACAO,
    "igot": IGOT,
    "medicina": MEDICINA,
    "psicologia": PSICOLOGIA,
    "ciencias": ciencias,
    "iseg-rem": iseg_rem,
    "lisbon-public-law": lisbon_public_law,
    "isep": isep,
    "politecnica-beja": politecnica_beja,
    "nova-fcsh": nova_fcsh,
    "ese": ESE,
    "ess": ESS,
    "politecnica-santarem-docentes": politecnica_santarem_docentes,
}


def obter_vagas(nome, coletor, hoje, dados):
    """Usa o arquivo bruto de hoje, se existir, para visitar o site só uma vez por dia."""
    arquivo = dados / "brutos" / f"{nome}-{hoje}.csv"
    if arquivo.exists():
        print(f"{nome}: já coletado hoje, usando {arquivo.name}")
        return ler_csv(arquivo)
    vagas = coletor.coletar(hoje=hoje)
    gravar_csv(vagas, arquivo)
    return vagas


def cronometrar(*argumentos):
    """Devolve as vagas (ou o erro) e quantos segundos a fonte demorou."""
    inicio = time.monotonic()
    try:
        resultado = obter_vagas(*argumentos)
    except Exception as erro:  # uma fonte com problema não para as outras
        resultado = erro
    return resultado, round(time.monotonic() - inicio)


def recarregar(conexao, coletores, hoje, dados):
    """Passa de novo ao banco os arquivos brutos da última semana.

    Repetir não muda nada, porque o banco atualiza a vaga em vez de a duplicar e nunca
    deixa um arquivo antigo desfazer um recente. Serve para uma correção feita num arquivo
    bruto chegar ao banco sem ninguém mexer nele fora do GitHub Actions.
    """
    for nome, coletor in coletores.items():
        for atras in range(DIAS_PARA_RECARREGAR, 0, -1):
            dia = (date.fromisoformat(hoje) - timedelta(days=atras)).isoformat()
            arquivo = dados / "brutos" / f"{nome}-{dia}.csv"
            vagas = ler_csv(arquivo) if arquivo.exists() else []
            if not vagas:
                continue
            try:
                banco.guardar(conexao, coletor.FONTE, dia, vagas)
            except Exception as erro:  # um arquivo antigo não pode parar a coleta de hoje
                print(f"AVISO: {arquivo.name} não foi recarregado: {erro!r}", file=sys.stderr)


def executar(coletores=COLETORES, hoje=None, dados=DADOS, espera=ESPERA_SEGUNDOS):
    """Coleta cada fonte, com uma segunda tentativa. Devolve os nomes das que falharam."""
    hoje = hoje or date.today().isoformat()
    dados.mkdir(parents=True, exist_ok=True)
    falhas = list(coletores)
    with closing(banco.abrir(dados / "observatorio.db")) as conexao:
        recarregar(conexao, coletores, hoje, dados)
        for tentativa in (1, 2):
            if tentativa == 2 and falhas:
                # Muitas falhas são passageiras, e um dia sem coleta não volta.
                print(f"Nova tentativa em {espera} segundos: {', '.join(falhas)}")
                time.sleep(espera)
            pendentes, falhas = falhas, []
            # As visitas correm em paralelo, porque quase todo o tempo é de espera. A gravação
            # fica aqui, uma fonte de cada vez e na ordem da lista: no SQLite, só um pode
            # escrever de cada vez.
            with ThreadPoolExecutor(AO_MESMO_TEMPO) as equipa:
                visitas = {nome: equipa.submit(cronometrar, nome, coletores[nome], hoje, dados)
                           for nome in pendentes}
                for nome, visita in visitas.items():
                    coletor = coletores[nome]
                    vagas, segundos = visita.result()
                    try:
                        if isinstance(vagas, Exception):
                            raise vagas
                        # Só algumas fontes podem ter um dia sem vagas (ver cada coletor).
                        aceita_zero = getattr(coletor, "ACEITA_ZERO", False)
                        novas = banco.guardar(conexao, coletor.FONTE, hoje, vagas, aceita_zero)
                        print(f"{nome}: {len(vagas)} vagas lidas, {novas} novas ({segundos} s)")
                    except Exception as erro:
                        falhas.append(nome)
                        print(f"AVISO: {nome} falhou (tentativa {tentativa}, "
                              f"{segundos} s): {erro!r}",
                              file=sys.stderr)
        banco.classificar(conexao)
        visiveis = conexao.execute("SELECT COUNT(*) FROM observatorio").fetchone()[0]
        print(f"Total no banco: {banco.contar(conexao)} vagas, "
              f"{visiveis} no observatório (sem técnicas nem repetidas)")
    return falhas


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    opcoes = argparse.ArgumentParser()
    opcoes.add_argument("--teste", action="store_true",
                        help="visita os sites, mas não grava no histórico")
    if opcoes.parse_args().teste:
        with tempfile.TemporaryDirectory() as pasta:
            falhas = executar(dados=Path(pasta))
    else:
        falhas = executar()
    # Sair com erro faz o GitHub Actions marcar a coleta como falha e avisar.
    sys.exit(1 if falhas else 0)
