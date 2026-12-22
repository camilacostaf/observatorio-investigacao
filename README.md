# Observatório das vagas de investigação em Portugal

**Site: https://camilacostaf.github.io/observatorio-investigacao/**

*Nome provisório. Projeto em construção: cinquenta e quatro fontes já são coletadas todos os dias.*

Um site gratuito para:

1. reunir num só lugar as bolsas e vagas de investigação em Portugal, de todas as áreas;
2. guardar o histórico dessas vagas e publicar, no fim de 2027, um balanço do que elas dizem sobre a carreira científica no país.

O projeto dá atenção especial às ciências sociais, às humanidades, aos politécnicos e às regiões menos cobertas por outros agregadores.

## Como vai funcionar

fontes → coletores → dados brutos → limpeza → remoção de repetidas → SQLite → site e análises

## Princípios

- Vagas encerradas saem do site, mas nunca são apagadas do banco.
- Informação desconhecida fica vazia ou "a confirmar". Nada é inventado.
- A coleta respeita o `robots.txt` e os termos de cada site.
- Não são recolhidos dados pessoais de júris ou candidatos.
- A fonte oficial prevalece sempre.

## Como as vagas são classificadas

- **Área:** as 6 grandes áreas da OCDE (FOS), por palavras do anúncio. Uma vaga que aceita várias áreas conta em todas. Sem indicação clara, fica "a confirmar".
- **Fora do observatório:** vagas técnicas e administrativas.
- **Repetidas:** a mesma vaga no Diário da República e no site da universidade conta uma vez.

## Tecnologias

Python, SQLite, SQL, pytest, GitHub Actions, GitHub Pages, HTML, CSS e JavaScript.

## Fontes cobertas

| Fonte | Desde |
|---|---|
| Universidade do Porto | 22/12/2026 |
| Universidade de Coimbra | 22/12/2026 |
| Diário da República, 2.ª série | 22/12/2026 |
| FCT (bolsas e emprego científico) | 22/12/2026 |
| Iscte (universidade) | 22/12/2026 |
| Iscte Conhecimento e Inovação (centros de investigação) | 22/12/2026 |
| Instituto de História Contemporânea (NOVA FCSH) | 22/12/2026 |
| Universidade do Minho (docentes e investigadores) | 22/12/2026 |
| Centro de Estudos de Comunicação e Sociedade (U.Minho) | 22/12/2026 |
| Centro Algoritmi, Lab2PT, CBMA e CIPsi (U.Minho) | 22/12/2026 |
| Universidade de Lisboa | 22/12/2026 |
| Instituto Superior Técnico (bolsas) | 22/12/2026 |
| NOVA FCT | 22/12/2026 |
| UTAD (bolsas) | 22/12/2026 |
| Universidade da Beira Interior | 22/12/2026 |
| Universidade de Évora (bolsas) | 22/12/2026 |
| Universidade dos Açores | 22/12/2026 |
| Universidade Aberta | 22/12/2026 |
| Universidade de Leiria e Oeste | 22/12/2026 |
| Universidade Politécnica de Lisboa | 22/12/2026 |
| Universidade Politécnica de Coimbra | 22/12/2026 |
| Universidade Politécnica de Bragança | 22/12/2026 |
| Universidade Politécnica de Viana do Castelo | 22/12/2026 |
| Universidade Politécnica de Setúbal | 22/12/2026 |
| Universidade Politécnica de Santarém | 22/12/2026 |
| Universidade Politécnica de Castelo Branco | 22/12/2026 |
| Universidade Politécnica da Guarda | 22/12/2026 |
| Universidade Politécnica do Cávado e do Ave | 22/12/2026 |
| INESC TEC | 22/12/2026 |
| INESC-ID | 22/12/2026 |
| i3S | 22/12/2026 |
| GIMM | 22/12/2026 |
| IEETA (Universidade de Aveiro) | 22/12/2026 |
| LIP | 22/12/2026 |
| IPMA | 22/12/2026 |
| INIAV | 22/12/2026 |
| Universidade Lusófona | 22/12/2026 |
| Católica, Instituto de Estudos Políticos | 22/12/2026 |
| Fundação Calouste Gulbenkian | 22/12/2026 |
| Fundação Oriente | 22/12/2026 |
| ULisboa, Faculdade de Letras (bolsas) | 22/12/2026 |
| ULisboa, Instituto de Educação (bolsas) | 22/12/2026 |
| ULisboa, Instituto de Geografia e Ordenamento do Território (bolsas) | 22/12/2026 |
| ULisboa, Faculdade de Medicina (bolsas) | 22/12/2026 |
| ULisboa, Faculdade de Psicologia (bolsas) | 22/12/2026 |

## Preparar o ambiente (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Coletar e testar

```powershell
python coletar.py --teste
python -m pytest
```

Para ver o site no computador, em http://localhost:8765:

```powershell
python gerar_site.py
python -m http.server 8765 --directory site
```

A coleta oficial roda todos os dias no GitHub Actions e grava em `dados/`. No computador, use o modo `--teste`, que visita os sites sem gravar. Os testes com `pytest` não acessam a internet.

| Onde | O que é |
|---|---|
| `coletores/` | um arquivo por sistema ou fonte, mais o formato comum |
| `limpeza.py` | regras de área científica, vagas técnicas e repetidas |
| `banco.py` | estrutura do banco e regras do histórico |
| `gerar_site.py` | escolhe as vagas abertas e gera os dados do site |
| `observatorio.py` | roda as consultas e resume as vagas por trimestre |
| `consultas/` | as perguntas do observatório em SQL, uma por arquivo |
| `site/` | páginas do site, em HTML, CSS e JavaScript simples |
| `dados/brutos/` | o que cada fonte mostrou em cada dia |
| `dados/observatorio.db` | banco SQLite com todas as vagas já vistas |

## Transparência

O código deste projeto é desenvolvido com o [Claude Code](https://claude.com/claude-code), sob a direção e a revisão de Camila Costa.
