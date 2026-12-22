# Observatório das vagas de investigação em Portugal

*Nome provisório. Projeto em construção: a primeira fonte já é coletada, mas ainda não há site.*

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

## Tecnologias

Python, SQLite, SQL, pytest, GitHub Actions, GitHub Pages, HTML, CSS e JavaScript.

## Preparar o ambiente (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Coletar e testar

```powershell
python -m coletores.porto
python -m pytest
```

A coleta grava uma tabela em `dados/`. Os testes usam páginas salvas e não acessam a internet.

## Transparência

O código deste projeto é desenvolvido com o [Claude Code](https://claude.com/claude-code), sob a direção e a revisão de Camila Costa.
