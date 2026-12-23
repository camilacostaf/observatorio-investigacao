# Radar da Investigação

Observatório das bolsas, contratos e vagas de docência na investigação em Portugal.

**Site: https://camilacostaf.github.io/observatorio-investigacao/**

*Projeto em construção, com 68 fontes ligadas em dezembro de 2026.*

Um site gratuito para:

1. reunir num só lugar as bolsas e vagas de investigação em Portugal, de todas as áreas;
2. guardar o histórico dessas vagas e publicar, no fim de 2027, um balanço do que elas dizem sobre a carreira científica no país.

O projeto dá atenção especial às ciências sociais, às humanidades, aos politécnicos e às regiões menos cobertas por outros agregadores.

## Como funciona

fontes → coletores → dados brutos → limpeza → remoção de repetidas → SQLite → site e análises

## Princípios

- Vagas encerradas saem do site, mas nunca são apagadas do banco.
- Informação desconhecida fica vazia ou "a confirmar". Nada é inventado.
- A coleta respeita o `robots.txt` e os termos de cada site.
- Não são recolhidos dados pessoais de júris ou candidatos.
- A fonte oficial prevalece sempre.

## Como as vagas são classificadas

- **Área:** as 6 grandes áreas da OCDE (FOS), por palavras do anúncio. Uma vaga que aceita várias áreas conta em todas. Sem indicação clara, fica "a confirmar".
- **Grau mínimo:** o que o anúncio ou o título diz e, nos professores universitários e investigadores, o que a lei exige.
- **Fora do observatório:** vagas técnicas e administrativas, promoções internas e bolsas que só pagam a propina.
- **Repetidas:** a mesma vaga no Diário da República e no site da universidade conta uma vez.

## Práticas de engenharia e análise de dados

### Engenharia de dados

- **Pipeline de ponta a ponta (ETL):** extração, limpeza, carga em SQLite e publicação, uma vez por dia, no [GitHub Actions](.github/workflows/coleta.yml).
- **Web scraping e integração de fontes:** páginas HTML, listas em JSON, RSS e editais em PDF, todos convertidos para o [mesmo formato](coletores/comum.py).
- **Dados brutos separados dos tratados:** o que cada fonte mostrou em cada dia fica em [CSV](dados/brutos), e a classificação pode ser refeita sem coletar de novo.
- **Carga idempotente e histórico:** repetir a coleta não duplica vagas, e cada uma guarda a [primeira e a última vez em que foi vista](banco.py).
- **Qualidade dos dados:** validação do formato, avisos para prazos impossíveis e para fontes que devolvem zero, e [deduplicação](limpeza.py) entre fontes.
- **Tolerância a falhas:** uma fonte com erro não para as outras e tem uma segunda tentativa.
- **Paralelismo:** até oito fontes [ao mesmo tempo](coletar.py), com uma pausa mínima entre pedidos ao mesmo site.
- **Observabilidade:** duração e erros de cada fonte no registro, e aviso no site quando uma fonte não é lida.
- **Testes e CI/CD:** [testes com páginas guardadas](testes), sem internet, a cada mudança no código, e publicação automática do site.

### Análise de dados

- **Consultas em SQL:** [uma por pergunta](consultas), com visões, CTEs, funções de janela (`LAG`) e comparação entre períodos.
- **Classificação por regras:** área científica segundo a OCDE, vínculo e grau mínimo, a partir de texto livre.
- **Escolha das medidas:** mediana para os dias de candidatura, porque um prazo muito longo distorce a média.
- **Controle de viés:** a comparação entre períodos usa só as fontes acompanhadas durante todo o tempo e as vagas surgidas depois de cada uma entrar.
- **Dados em falta à vista:** os gráficos mostram quantas vagas não têm a informação, em vez de as esconder.
- **Visualização:** [gráficos](site/numeros.js) em JavaScript, cada um com a sua tabela de números.

### Ética e governança

- O robô identifica-se e não contorna bloqueios, logins nem CAPTCHAs.
- O balanço descreve vagas publicadas, e não pessoas contratadas.

## Tecnologias

| Para quê | Ferramentas |
|---|---|
| Coleta | Python, httpx, Beautiful Soup, pypdf |
| Armazenamento e análise | SQLite, SQL |
| Testes | pytest |
| Automação e publicação | GitHub Actions, GitHub Pages |
| Site | HTML, CSS e JavaScript, sem framework |

## Fontes cobertas

Universidades públicas, politécnicos, centros e laboratórios de investigação, universidades privadas e fundações, além do Diário da República e da FCT.

A lista completa está na [página Fontes](https://camilacostaf.github.io/observatorio-investigacao/fontes.html), com o que cada uma cobre, desde quando e a última verificação.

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
