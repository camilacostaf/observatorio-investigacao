# Radar da Investigação

Nome escolhido pela Camila em 23/12/2026 (antes, "Observatório das vagas de investigação"). O repositório, o endereço do site e a identificação do robô mantêm `observatorio-investigacao`, por decisão dela. Antes de divulgar, passar direto para um domínio próprio (`radardainvestigacao.pt` estava livre nesse dia; é ela quem compra). "Observatório" continua a ser a parte de análise.

Este arquivo orienta o Claude Code em todas as sessões deste projeto.

## O que estamos construindo

Site no ar desde 22/12/2026: https://camilacostaf.github.io/observatorio-investigacao/

Um site gratuito que:

1. reúne num só lugar as bolsas e vagas de investigação em Portugal, de **todas as áreas e todas as fontes possíveis**;
2. guarda o histórico para publicar, no fim de 2027, um balanço do que as vagas dizem sobre a carreira científica no país.

Diferencial: cobrir bem ciências sociais, humanidades, politécnicos e regiões que outros agregadores deixam de fora, e transformar os dados em análise.

## Quem é a Camila e como trabalhar com ela

- Tem base de Python e SQL, conhece o básico de GitHub e está em transição para engenharia de dados.
- É doutora em Sociologia: use isso nas decisões de classificação e análise.
- **Você escreve o código. Ela quer entender tudo o que foi feito.**
- Ela quer terminar o mais rápido possível. Seja didático, mas objetivo.
- Fale em português do Brasil.

## Formato de cada etapa (obrigatório)

Trabalhe em uma etapa por vez, nesta ordem:

1. **Antes de programar:** diga em até 5 linhas o que vamos fazer, por que é necessário e onde isso fica no caminho dos dados.
2. **Tecnologias:** para cada ferramenta nova, explique o que é, por que a escolhemos e qual seria a alternativa.
3. **Código:** escreva em partes pequenas, com nomes claros. Comente o motivo das decisões, não o óbvio.
4. **Rodar e mostrar:** execute e mostre o resultado real (linhas da tabela, contagens). Nunca diga que funciona sem ter rodado.
5. **Percorrer o código:** explique os trechos principais em linguagem simples.
6. **Conferir o entendimento:** faça 2 perguntas curtas, sendo uma do tipo "o que aconteceria se...". Corrija com gentileza e explique de novo se for preciso.
7. **Diário:** acrescente em `APRENDIZADO.md` o que foi feito, os conceitos novos e como ela explicaria a etapa numa entrevista.
8. **Commit** com mensagem clara. Pergunte antes do primeiro push e antes de publicar o site.

Não comece a etapa seguinte sem o "ok" dela. Se ela pedir para acelerar, encurte as explicações, mas mantenha os passos 1, 4 e 7.

## Tecnologias

- **Python**: coleta e limpeza (`httpx`, `beautifulsoup4`, `feedparser` para RSS; `pypdf` só para os editais em PDF que o robots.txt permite ler, com `cryptography` para abrir os que vêm cifrados sem senha)
- **SQLite**: banco de dados num único arquivo, sem servidor
- **SQL**: consultas e análises
- **pytest**: testes dos coletores com páginas salvas, sem depender da internet
- **GitHub Actions**: roda tudo uma vez por dia
- **GitHub Pages**: publica o site estático
- **HTML, CSS e JavaScript simples**: página com filtros, sem framework

Não acrescente ferramentas pesadas (Airflow, Spark, Docker, nuvem paga) sem explicar por que o projeto passou a precisar delas.

## Caminho dos dados

fontes → coletores → dados brutos → limpeza → remoção de repetidas → SQLite → site e análises

Todos os coletores entregam o **mesmo formato**:

| Campo | Observação |
|---|---|
| `id` | estável entre coletas |
| `titulo` | |
| `instituicao`, `unidade`, `cidade` | |
| `vinculo` | bolsa, contrato, docência ou outro. Separar bolsa de contrato é essencial |
| `area` | com a categoria "a confirmar" quando houver dúvida |
| `grau_exigido` | o grau mínimo que a pessoa já tem: licenciatura, mestrado, doutoramento ou desconhecido |
| `data_abertura`, `prazo` | formato AAAA-MM-DD |
| `link_oficial` | |
| `fonte` | |
| `primeira_vez_visto`, `ultima_vez_visto` | |

O valor pago fica fora da primeira versão.

## Regras dos dados

- **Nunca apagar uma vaga encerrada.** O site esconde as vencidas; o banco guarda todas.
- Guardar a data em que cada fonte entrou. No balanço, comparar só fontes cobertas durante todo o período: fonte nova não é crescimento de vagas.
- Não inventar dados. Prazo ou área desconhecidos ficam vazios ou "a confirmar". Prazo impossível (anterior à publicação) também fica vazio, com aviso.
- **Corrigir um arquivo bruto:** a coleta passa de novo ao banco os CSV dos últimos 7 dias (`recarregar`, em `coletar.py`). Corrigir o CSV, fazer commit e enviar dentro desse prazo; nunca mexer no `.db` à mão. Coletor alterado no mesmo dia não refaz o CSV desse dia.
- Se uma fonte que costuma ter vagas devolver zero, avisar em vez de falhar em silêncio.
- **Áreas:** as 6 grandes áreas da OCDE (FOS). A vaga fica com todas as que aceita, então a soma das áreas passa do total de vagas. O texto original nunca é alterado.
- **Cores das áreas** (versão escolhida pela Camila, 23/12/2026): etiquetas de fundo claro na lista de vagas, definidas em `site/estilo.css`. O menu "Área" fica sem cor. Não usar vermelho, reservado ao prazo a terminar.
- **Vagas técnicas e administrativas não entram no observatório** (decisão da Camila, 22/12/2026).
- **Promoções internas e bolsas que só pagam a propina não entram** (decisão da Camila, 23/12/2026). A regra vale para todas as fontes: `fica_de_fora`, em `limpeza.py`. Só reconhece o que o título diz.
- **Áreas decididas pela Camila (23/12/2026):** Geografia Física conta como ciências exatas e naturais; no CES e no ICS-ULisboa, a vaga que não diz a área fica em Ciências sociais.
- **Assistentes de investigação entram, como contrato, em todas as fontes** (decisão da Camila, 22/12/2026). Assistentes técnicos e administrativos não. A regra comum é `DE_INVESTIGACAO`, em `coletores/comum.py`.
- Site e análises leem a visão `observatorio`, que já exclui técnicas e repetidas, e nunca a tabela `vagas` diretamente.
- **Fonte nova:** além do coletor em `coletar.py`, acrescentar a descrição em `FONTES`, no `gerar_site.py` (um teste avisa se faltar).
- **Editais em PDF:** usar `coletores/editais.py` (texto, período e área). O PDF é lido na memória e nunca guardado, porque traz os nomes do júri. Só onde o robots.txt permite.
- **Área que só está no anúncio:** se a lista não disser a área, o coletor chama `completar`, em `coletores/editais.py`, que abre o anúncio (e o edital, com `abrir_edital=True`). Usado no ISEP, Leiria, Técnico, GIMM, IGOT e UTAD. A área tem de estar escrita como "Área Científica"; não a deduzir do curso pedido. O banco mantém a área já lida se uma leitura posterior falhar; para a apagar de propósito, não basta pôr "a confirmar" no CSV.
- **Grau mínimo:** se a vaga aceita licenciados e mestres, vale licenciatura. O site e as análises leem a tabela `vaga_graus`, e não `grau_exigido`: ela junta o que o anúncio diz ao que se descobre no título (`descobrir_grau`, em `limpeza.py`). Professores universitários e investigadores (nível inicial, auxiliar, principal, coordenador) contam como doutoramento, por lei; nos politécnicos, só o professor coordenador principal, porque para adjunto e coordenador o título de especialista também serve (conferido nos diplomas em 23/12/2026). Bolsas de iniciação, de doutoramento ou para estudantes ficam "estudante" (decisão da Camila, 23/12/2026), mas só quando nem o anúncio nem o título dizem o grau que a pessoa já tem: "estudante licenciado" é licenciatura. A categoria só existe em `vaga_graus`; nos CSV, `grau_exigido` continua com os quatro valores.
- **Permissões do PDF:** se o PDF não autorizar copiar o texto, `ler_paginas` não o lê. Não contornar.
- **Prazo em dias úteis** (manter a data calculada, com o aviso: decisão da Camila, 23/12/2026)**:** quando o edital diz só "N dias úteis a contar da publicação", usar `somar_dias_uteis`, em `coletores/editais.py`, e juntar a fonte a `PRAZO_CALCULADO`, no `gerar_site.py`, para o site avisar o leitor. A universidade pode contar de outra forma: num concurso do Porto, o portal dava dois dias a menos. Contagem que começa na publicação na BEP fica sem prazo. Só com a data de publicação e o número de dias escritos no próprio edital.
- **Consulta nova:** um arquivo `.sql` em `consultas/`, chamado em `observatorio.py`. Nas análises, instituição nova que cair em "Outras" pede um nome nas listas desse arquivo.
- **Viés do primeiro dia:** quando uma fonte entra, vemos as vagas já abertas, e as de prazo longo aparecem mais. No balanço, contar só vagas surgidas depois da entrada da fonte. `consultas/comparacao.sql` já faz isso e exclui fontes que ficaram mais de 7 dias seguidos sem coleta. É a única consulta que lê também as repetidas, para uma fonte nova não esconder vagas que outra já mostrava.
- O balanço descreve **vagas publicadas**, não quem foi contratado.
- Não recolher dados pessoais de júris ou candidatos.

## A acompanhar: bolsas de doutoramento passam a contratos

Situação em 23/12/2026, pelas notícias; não encontrámos lei nem regulamento:
- Anúncio do Governo de 17/12/2026: os novos doutoramentos financiados pela AI² terão contrato de trabalho a partir de 2027. Quem já tem bolsa não muda. As bolsas de projeto (BI, BII) não fazem parte do anúncio, e o Estatuto do Bolseiro não foi revogado. Por decidir: valor, quem contrata e calendário.
- Autonomia2 substitui o CEEC (concurso previsto para fevereiro de 2027). Carreira2 substitui o FCT-Tenure (primeiro trimestre de 2027).
- Ver: calendário da AI² em janeiro; fim da consulta pública dos programas em 22/01/2027; abertura do Autonomia2 em fevereiro.

O que rever no Radar, só quando houver regulamento ou títulos reais:
- **Balanço:** contar os contratos de doutoramento à parte e marcar a data da mudança. Uma subida dos contratos pode ser troca de nome, e não mais emprego. Um concurso nacional conta como um anúncio, seja qual for o número de lugares.
- **Grau:** "Contrato de doutoramento em..." fica hoje "desconhecido"; "contrato para doutorando" já fica "estudante" (`GRAUS`, em `limpeza.py`).
- **Coleta:** `coletores/fct.py` lê fct.pt. Ver se os concursos passam para um site da AI². Se os filtros mudarem de nome, o coletor avisa.

## Regras de coleta

- **Quem coleta é o GitHub Actions**, todos os dias. No computador, usar só `python coletar.py --teste`: se os dois gravarem, o banco entra em conflito, e um arquivo `.db` não se junta como texto.
- Antes de mexer no código, e de novo antes de cada `git push`, rodar `git pull --rebase` para trazer as coletas do robô.
- Verificar o `robots.txt` e os termos de cada site antes de programar o coletor.
- Identificar o robô com nome e contato, esperar pelo menos 2 segundos entre pedidos ao mesmo site e coletar uma vez por dia. Quem falhar tem só uma segunda tentativa, no fim da coleta.
- **Coleta em paralelo:** até 8 fontes ao mesmo tempo (`AO_MESMO_TEMPO`, em `coletar.py`). O `Rodizio`, em `comum.py`, garante os 2 segundos quando dois coletores visitam o mesmo site, por isso todo coletor tem de usar `criar_cliente`. Se dois partilharem um site que pede uma pausa maior, o `Rodizio` não chega: é preciso tratar esse caso.
- **Fonte sem leitura:** a página Fontes mostra sozinha as que não foram lidas na última coleta.
- Não contornar bloqueios, logins ou CAPTCHAs.
- **Fontes que falharam só no GitHub em 23/12/2026** (de manhã, depois de responderem na véspera): CBMA, JusGov, ICVS, Cávado e Ave, Lusófona, Gulbenkian e Lisbon Public Law. JusGov e Lisbon Public Law mostraram uma página antirrobô. Ver se continua: se falharem vários dias seguidos, passam a `[!]` e pede-se autorização.
- **Pedidos de autorização:** os textos e as respostas ficam em `pedidos-de-autorizacao.md`, só no computador da Camila. Quem envia é ela. Só ligar uma fonte `[!]` depois de um sim registado ali.
- **LinkedIn:** não coletar, os termos proíbem robôs. Usar só para divulgar.
- **Euraxess europeu:** o robots.txt bloqueia a busca. Pedir autorização ou acesso oficial.
- **BEP:** confirmar o acesso. Avaliar o projeto de dados abertos https://empregopublico.github.io/ e a sua licença.

## Mapa de fontes

Situação: `[ ]` por fazer, `[~]` em curso, `[x]` funcionando, `[!]` depende de autorização.
Só há endereço nas fontes já localizadas. Confirmar todos antes de programar.

### Lote 1: primeiro site no ar
- [x] Universidade do Porto: https://www.apply.up.pt/search?filters=public_status%3A%3D%3D%3Aopen (desde 22/12/2026; paginação com `&page=2`; não abrir a página de detalhe, que traz nomes do júri)
- [ ] Universidade do Porto, notícias: https://noticias.up.pt/oportunidades/?prazo=abertas
- [x] Universidade de Coimbra: https://www.apply.uc.pt/search?filters=public_status%3A%3D%3D%3Aopen (desde 22/12/2026; mesmo sistema do Porto; não informa a faculdade)
- [x] Diário da República, 2.ª série (RSS): https://files.diariodarepublica.pt/rss/serie2-html.xml (desde 22/12/2026; só a edição do dia; o prazo e a área vêm do PDF gratuito da edição, em files.diariodarepublica.pt/gratuitos/2s/; os dois trazem nomes de pessoas, guardar só o prazo e a área)
- [x] FCT / AI²: https://www.fct.pt/concursos/ (desde 22/12/2026; só bolsas e emprego científico; zero é normal fora de época)

### Lote 2: ciências sociais e humanidades (diferencial)
- [x] ICS-ULisboa: https://www.ics.ulisboa.pt/info/concursos (desde 22/12/2026; bolsas e contratos a termo, os de carreira vêm do portal da ULisboa e do Diário; texto corrido, conferir quando aparecer a primeira vaga; os títulos trazem o nome de quem coordena, não guardar)
- [x] CIES, DINÂMIA'CET, CEI e CIS (Iscte): pelos dois portais do Iscte, ver Lote 3. O endereço cies.iscte.pt tem o certificado inválido
- [x] CES: https://www.ces.uc.pt/pt/agenda-noticias/emprego-bolsas-estagios (desde 22/12/2026; zero é normal; conferir quando aparecer a primeira vaga; a descrição traz o nome de quem coordena, não guardar)
- [!] CEIS20 (Coimbra): www.uc.pt recusa o robô (erro 403). Não contornar
- [x] IHC: https://ihc.fcsh.unl.pt/oportunidades/ (desde 22/12/2026; mantém vencidas na lista)
- [x] CICS.NOVA: pelas bolsas da NOVA FCSH (ver Lote 3) e pelo Diário, no caso dos investigadores. As notícias do centro (https://www.cics.nova.fcsh.unl.pt/wp-json/wp/v2/noticia) repetem essas vagas, mas uma bolsa do polo de Évora, em março de 2026, tinha o edital só ali: conferir de tempos em tempos
- [!] CRIA: o site recusa o robô (erro 403). Não contornar; pedir autorização. As bolsas do CRIA-Iscte entram pelo Iscte
- [ ] Instituto de Sociologia da U.Porto: https://isociologia.up.pt/ (conferido de novo em 22/12/2026: o menu, a página inicial e o mapa do site não têm página de vagas)
- [x] CECS (Minho): API do WordPress em https://www.cecs.uminho.pt/wp-json/wp/v2/posts (desde 22/12/2026; o servidor não envia o certificado intermediário, ver `comum.py`)
- [ ] ICS (Minho): https://www.ics.uminho.pt/pt/Extensao/Paginas/Oportunidades-no-ICS.aspx (em 22/12/2026 só mostrava anúncios antigos, sem ano)
- [ ] Plataforma 9: https://plataforma9.com/financiamento.htm (agregador: serve para conferir se perdemos vagas; decidir com a Camila se vira fonte)

### Lote 3: outras universidades públicas
- [x] Lisboa: https://www.ulisboa.pt/info/recrutamento (desde 22/12/2026; o robots.txt pede 10 segundos entre pedidos)
- [x] Técnico, bolsas: https://drh.tecnico.ulisboa.pt/bolseiros/recrutamento/ (desde 22/12/2026; a tabela tem o nome do responsável, não guardar)
- [x] Lisboa, bolsas publicadas só nas faculdades: Letras, Instituto de Educação, IGOT, Medicina e Psicologia (desde 22/12/2026; ver `coletores/ulisboa_faculdades.py`; docentes e investigadores vêm do portal central)
- [!] ISCSP: https://www.iscsp.ulisboa.pt/pt/investigacao/apoios-a-investigacao/bolsas-de-i-d (o prazo só está nos PDF de /uploads/, bloqueado no robots.txt. Pedir autorização)
- [x] Ciências (ULisboa) e FCiências.ID: https://concursus.ciencias.ulisboa.pt/concursos (desde 22/12/2026; bolsas e contratos de doutorados, os docentes vêm do portal central; os dados vêm em JSON dentro da página; ler só as 6 primeiras páginas, cerca de três meses)
- [x] Lisbon Public Law, centro de Direito da ULisboa: https://lisbonpubliclaw.pt/open-calls/ (desde 22/12/2026; a "Bolsa de Jovens Investigadores" é uma lista de consultores, não uma bolsa; a descrição traz o nome de quem coordena, não abrir)
- [x] ISEG, consórcio REM (Economia e Matemática): https://rem.rc.iseg.ulisboa.pt/jobs/ (desde 22/12/2026; zero é normal, a última vaga fechou em abril de 2025)
- [ ] ISEG, o que falta: o CSG (https://csg.rc.iseg.ulisboa.pt/vacancies/) e o ADVANCE tinham o certificado vencido em 22/12/2026, tentar de novo. O CEsA abre, sem bolsas abertas nesse dia. As notícias do ISEG anunciam bolsas, mas quase nunca dizem o prazo
- [ ] Direito, outros centros: no CIDP (https://www.cidp.pt/) não localizei lista de bolsas de investigação
- [x] NOVA FCT: https://www.fct.unl.pt/recrutamento/concursos-abertos (desde 22/12/2026; docentes e investigadores; robots.txt pede 10 segundos)
- [x] NOVA FCSH, bolsas: https://www.fcsh.unl.pt/faculdade/concursos_para_bolseiros/ (desde 22/12/2026; bolsas de todos os centros, com área e prazo na lista; as do IHC ficam de fora porque já vêm do site dele; robots.txt pede 15 segundos, e lemos uma página só)
- [x] NOVA FCSH, docentes: https://apply.fcsh.unl.pt/search?filters=public_status%3A%3D%3D%3Aopen (desde 22/12/2026; mesmo sistema do Porto; zero é normal)
- [ ] NOVA FCSH, investigadores: https://www.fcsh.unl.pt/faculdade/concursos_para_investigadores/ (sem prazos na lista, e quase todos são avisos do Diário, que já coletamos)
- [x] NOVA IMS: https://novaims.unl.pt/pt/quem-somos/bolsa-de-emprego/ (desde 22/12/2026; docentes; a lista não mostra o prazo, que é calculado a partir do edital do Diário em PDF; se aparecer uma bolsa ou um investigador sem edital do Diário, o robô avisa e não a guarda)
- [x] Minho: https://recrutamento.uminho.pt/ (desde 22/12/2026; só docentes e investigadores; os termos pedem para citar a UMinho, o endereço e a data)
- [x] Minho, centros: Algoritmi, Lab2PT, CBMA, CIPsi, JusGov e ICVS (desde 22/12/2026; ver `coletores/minho_centros.py`; no CIPsi, "Aberto" não quer dizer que o prazo não passou; no JusGov, só as caixas antes de "Past Opportunities"; o texto do ICVS traz nomes de orientadores, não guardar)
- [!] Minho, CEB: o robots.txt bloqueia robôs de IA. Pedir autorização
- [!] Minho, CMEMS: a ligação segura do site falhou em 22/12/2026. Tentar de novo
- [!] Aveiro: https://www.ua.pt/pt/recrutamento (a página chega vazia e é montada por JavaScript; o robots.txt bloqueia /api/. Pedir autorização)
- [x] Iscte: https://recrutamento.iscte-iul.pt/jobs e https://recrutamento.conhecimentoinovacao.iscte-iul.pt/jobs (desde 22/12/2026; não abrir /content/files/, bloqueado no robots.txt; zero abertas é normal)
- [!] Algarve: https://www.ualg.pt/procedimentos-concursais (tem prazo e estado, mas o robots.txt bloqueia robôs de IA, como o do CEB; o nosso não é um deles. Decidir com a Camila)
- [x] Beira Interior: https://www.ubi.pt/sites/academicos/pt/pagina/recrutamento (desde 22/12/2026; docentes e investigadores; ler só as tabelas "a decorrer"; não abrir /Ficheiros/)
- [x] UTAD, bolsas: https://www.campus.utad.pt/bolsasinvestigacao/lista (desde 22/12/2026)
- [x] Évora, bolsas: https://www.uevora.pt/investigar/Oportunidades-de-Investigacao/concursos-bolsas-id (desde 22/12/2026; a lista vem de uma segunda chamada, igual à do navegador; a resposta traz nomes de utilizadores do site, não guardar)
- [x] Açores: https://uac.pt/pt-pt/recrutamento (desde 22/12/2026; docentes, investigadores e bolsas; não ler as listas de candidatos)
- [x] Universidade Aberta: https://apply.uab.pt/search?filters=public_status%3A%3D%3D%3Aopen (desde 22/12/2026; mesmo sistema do Porto; zero é normal)
- [ ] Madeira: não há página de vagas. As bolsas do CQM saem em https://www.uma.pt/noticia/, mas o robô só recebe o título, sem texto nem prazo
- [x] Évora, docentes: https://www.uevora.pt/universidade/organizacao/servicos/sadm/Concursos?folder=427 (desde 22/12/2026; pastas por ano e por concurso; o edital em PDF só diz "30 dias úteis", e o prazo é calculado; abrir só o edital, nunca os papéis do júri que estão ao lado)
- [x] Évora, investigadores: https://recrutamento.uevora.pt/processos-ativos (desde 22/12/2026; portal usado desde 2026, mesmo sistema da Guarda; zero é normal)
- [ ] UTAD, docentes e investigadores: https://recrutamento.utad.pt/procedimentos-ativos (em 22/12/2026 só tinha técnicos, e as páginas de concluídos que li, técnicos e chefias. Os docentes vêm do Diário, sem prazo)

### Lote 4: politécnicos
Todos os examinados apresentam-se como universidades: usar o nome atual e guardar o antigo aqui. No balanço, comparar "politécnicos" pela lista deste lote, não pelo nome.
- [x] Leiria, hoje Universidade de Leiria e Oeste: https://recrutamento.ipleiria.pt/processos-ativos (desde 22/12/2026; uma bolsa pode sair em duas listas)
- [x] Lisboa, hoje Universidade Politécnica de Lisboa: https://www.upl.pt/servicos/recursos-humanos/recrutamento/pessoal-docente e https://www.upl.pt/id-inovacao/bolsas/bolsas-de-investigacao (desde 22/12/2026; várias vagas sem prazo ficam de fora)
- [x] Coimbra, hoje Universidade Politécnica de Coimbra: https://www.ipc.pt/sobre/rh/procedimentos-concursais/ (desde 22/12/2026; o site não respondeu à primeira coleta do GitHub e respondeu à segunda. Se voltar a falhar sempre, pode ser bloqueio: não contornar, pedir autorização. Texto corrido, o código repete-se quando o concurso reabre)
- [x] Porto, ISEP: https://www.isep.ipp.pt/New/ViewNew/5672 (desde 22/12/2026; só bolsas; é uma notícia que o ISEP atualiza; muitos prazos vêm sem ano, vale o mais perto do dia da coleta)
- [x] Porto, ESE: https://www.ese.ipp.pt/anuncios/concursos/bolsas-de-investigacao-1/bolsas-de-investigacao (desde 22/12/2026; só bolsas; o prazo vem do edital em PDF; mantém em "abertos" bolsas que já fecharam)
- [x] Porto, ESS: https://www.ess.ipp.pt/e2s/recrutamento/bolsas-de-investigacao/bolsas-de-investigacao (desde 22/12/2026; só bolsas; lê os 8 editais mais novos, pela numeração)
- [ ] Porto, hoje Universidade Técnica do Porto, o que falta: os docentes da ESE e da ESS não têm prazo na página e já vêm do Diário. ISCAP e ESTG não tinham vagas de investigação em 22/12/2026. A página central só tem dirigentes. O portal de candidaturas exige login e CAPTCHA: não usar
- [x] Bragança, hoje Universidade Politécnica de Bragança: https://concursos.unipb.pt/ (desde 22/12/2026; a lista vem em JSON, pedida como o navegador faz; os docentes convidados estão noutro portal)
- [x] Viana do Castelo, hoje Universidade Politécnica de Viana do Castelo: https://www.ipvc.pt/ipvc/servicos/recursos-humanos/procedimentos-concursais/ (desde 22/12/2026; editais sem prazo ficam de fora)
- [x] Setúbal, hoje Universidade Politécnica de Setúbal: https://www.unips.pt/conhecer/organizacao/gestao-pessoas/recrutamento/candidaturas-abertas/ (desde 22/12/2026; sem vagas nossas nesse dia, conferir quando aparecer a primeira)
- [ ] Viseu, hoje Universidade Politécnica de Viseu: https://univiseu.pt/rh-docpublicos/ (docentes sem prazo; o separador "Bolsas de Investigação" dessa página estava vazio em 22/12/2026; ver de novo de tempos em tempos)
- [x] Santarém, hoje Universidade Politécnica de Santarém: https://www.unisantarem.pt/idi/bolsas-de-investigacao/ (desde 22/12/2026; só bolsas)
- [x] Santarém, docentes: https://recrutamento.ipsantarem.pt/processos-ativos (desde 22/12/2026; mesmo sistema da Guarda; o "Título de Especialista" não é vaga; zero é normal. Quando aparecer o primeiro docente, ver se ele repete um edital do Diário)
- [x] Castelo Branco, hoje Universidade Politécnica de Castelo Branco: https://www.ipcb.pt/conhecer/recursos-humanos/concursos/ (desde 22/12/2026; docentes e bolsas na mesma página)
- [x] Guarda, hoje Universidade Politécnica da Guarda: https://recrutamento.politecnicoguarda.pt/processos-ativos (desde 22/12/2026; mesmo sistema de Leiria; zero é normal)
- [x] Cávado e Ave, hoje Universidade Politécnica do Cávado e do Ave: https://ipca.pt/procedimentos-concursais/ (desde 22/12/2026; três listas; não abrir os PDF, bloqueados no robots.txt)
- [x] Beja, hoje Universidade Politécnica de Beja: https://www.ipbeja.pt/servicos/srh/Paginas/ProcedimentosConcursaisBolseiros.aspx (desde 22/12/2026; só bolsas; o prazo vem do edital em PDF, permitido no robots.txt, que pede 10 segundos; abre só as bolsas mexidas nos últimos 60 dias; o edital traz nomes do júri e a página o de quem publicou, não guardar). Os docentes estão noutra página, sem prazo
- [!] Portalegre, hoje Universidade Politécnica de Portalegre: o repositório https://pae.ipportalegre.pt tem no robots.txt "Disallow: /" para todos. Pedir autorização
- [!] Tomar, hoje Universidade Politécnica de Tomar: https://portal2.ipt.pt (o robots.txt bloqueia robôs de IA, como o do Algarve; o nosso não é um deles. Decidir com a Camila)

### Lote 5: centros e laboratórios
- [x] INESC TEC: https://inesctec.pt/opportunities/sitemap.xml (desde 22/12/2026; a lista usa /api/, bloqueado no robots.txt; o mapa do site é permitido. Ler da mais nova para trás e parar após 45 vencidas seguidas; a página traz o nome do orientador, não guardar)
- [x] INESC-ID: https://www.inesc-id.pt/team/positions/ (desde 22/12/2026; já publicou um prazo no ano 4216)
- [x] i3S: https://www.i3s.up.pt/job-opportunities (desde 22/12/2026; inclui IBMC, INEB e Ipatimup; datas no formato AA.MM.DD)
- [x] GIMM: https://gimm.pt/jobs/?status=open (desde 22/12/2026; mantém vencidas como abertas; as sem prazo na lista ficam de fora)
- [ ] ITQB: https://www.itqb.unl.pt/jobs/ (conferido de novo em 22/12/2026: o site novo tem o tipo `opportunities` em /wp-json/wp/v2/opportunities, mas as vagas só têm título e data, sem texto, prazo nem edital. Ver de novo de tempos em tempos)
- [x] Ipatimup: https://www.ipatimup.pt/emprego (desde 22/12/2026; os dados vêm em JSON dentro da página; nesse dia só havia um assistente técnico. Quando aparecer a primeira vaga de investigação, ver se ela também sai no i3S)
- [x] IEETA: https://www.ieeta.pt/join-us/ (desde 22/12/2026; só bolsas; primeira fonte de Aveiro)
- [x] LIP: https://www.lip.pt/?section=about&page=recruitment (desde 22/12/2026; os concursos vêm em JSON dentro da página; pode ter nomes de júri, não guardar; não assumir que tudo é Física)
- [x] IPMA: https://www.ipma.pt/pt/recrutamento/bolsas/ e /investigacao/ (desde 22/12/2026; o RSS de bolsas não traz o prazo)
- [x] INIAV: https://www.iniav.pt/bolsas-estagios e /procedimentos-concursais-e-de-mobilidade (desde 22/12/2026)
- [!] INSA: https://www.insa.min-saude.pt/category/institucional/instrumentos-de-gestao/recrutamento/ (o robots.txt permite e o site responde ao computador da Camila, mas recusa os pedidos do GitHub com erro 403. Coletor pronto e desligado em `coletores/insa.py`. Não contornar; pedir autorização)
- [x] LNEC: https://www.lnec.pt/careers/bic e /careers/application_c (desde 22/12/2026; a lista vem em JSON de /api/documents/, pedida como o navegador faz; a área das bolsas vem do aviso em PDF; não abrir as atas nem as listas de candidatos; já publicou um prazo em 2006)
- [x] Champalimaud: https://www.fchampalimaud.org/open-positions (desde 22/12/2026; a lista vem em JSON, pedida como a página faz; algumas vagas não têm data-limite, "até ser preenchida"; a lista mantém vagas esquecidas, até de 2023, por isso só lemos as publicadas nos últimos 180 dias; os psicólogos com contrato ficam de fora pela regra `DE_INVESTIGACAO`, decisão da Camila de 23/12/2026: são estágios profissionais)
- [!] INL e LNEG: o robots.txt bloqueia robôs de IA, como o do Algarve; o nosso não é um deles. Decidir com a Camila

### Lote 6: privadas e fundações
- [x] Católica, Instituto de Estudos Políticos: https://iep.lisboa.ucp.pt/pt-pt/concursos (desde 22/12/2026; um ou dois concursos por ano; não ler as listas de candidatos; robots.txt pede 10 segundos)
- [ ] Católica, outras faculdades: as páginas centrais de concursos deram 404 em 22/12/2026. Medicina tem https://fm.ucp.pt/pt-pt/about-overview/apresentacao/despachos-e-concursos, sem prazos. As outras publicam nas notícias
- [x] Lusófona: https://www.ulusofona.pt/api/search/vagas (desde 22/12/2026; a mesma chamada que a página /vagas faz; concursos internos de promoção ficam de fora)
- [ ] Europeia: https://emer.fa.em3.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_2001/jobs (portal da Oracle, com lista em JSON; estava sem nenhuma vaga em 22/12/2026, por isso não dá para aprender o formato. Ver de novo de tempos em tempos)
- [ ] Fernando Pessoa: https://www.ufp.pt/trabalhe-connosco/ (em 22/12/2026 só um assistente dentário, sem prazo na página)
- [ ] Autónoma, Portucalense e Lusíada: não localizei página de vagas a partir da página inicial
- [x] Gulbenkian: https://gulbenkian.pt/bolsas-lista/ (desde 22/12/2026; só os dois programas para investigar em Portugal, escolhidos à mão em `coletores/fundacoes.py`)
- [x] Fundação Oriente: https://www.foriente.pt/a-fundacao/bolsas (desde 22/12/2026; doutoramento e investigação; abre de 1 a 31/01/2027)
- [!] "la Caixa": o robots.txt permite, mas o site recusa o robô (erro 403). Coletor pronto e desligado em `coletores/fundacoes.py`. Não contornar; pedir autorização
- [ ] FLAD: as bolsas que vi são para períodos nos EUA, fora do âmbito
- [ ] Francisco Manuel dos Santos: não localizei bolsas nem vagas a partir da página inicial

### Dependem de autorização
- [!] Euraxess
- [!] BEP

Fontes novas podem ser acrescentadas a qualquer momento.

## Etapas

- [x] **0. Preparar:** pasta, ambiente virtual, Git e repositório público
- [x] **1. Primeiro coletor:** Porto, do HTML até uma tabela
- [x] **2. Formato comum e banco:** SQLite, histórico e a regra de nunca apagar
- [x] **3. Lote 1 completo:** Coimbra, Diário da República e FCT, com testes
- [x] **4. Automatizar:** GitHub Actions uma vez por dia. Vem antes do site porque histórico perdido não volta
- [x] **5. Limpar e classificar:** vínculo, área e vagas repetidas
- [x] **6. Site no ar:** filtros por área, vínculo, instituição e prazo; página "Fontes cobertas"; data da última verificação; aviso de que a fonte oficial prevalece
- [~] **7. Lotes 2 a 6:** novas fontes, começando pelas ciências sociais
- [~] **8. Observatório:** consultas SQL e gráficos, com um resumo por trimestre (desde 22/12/2026: `consultas/`, `observatorio.py` e a página Números; a comparação entre trimestres está pronta e aparece sozinha quando o 2.º trimestre de 2027 terminar)
- [ ] **9. Balanço de 2027**

## Referência

O projeto aberto Atalaia (https://github.com/Diogo-JSDias/atalaya, licença MIT) faz algo parecido. Pode ser consultado para entender como uma fonte funciona. Se algum código for reaproveitado, manter o aviso da licença e dar crédito no README.

No README, registrar com transparência que o código foi desenvolvido com o Claude Code. Os commits não levam a assinatura `Co-Authored-By: Claude` (decisão da Camila, 23/12/2026): a frase do README basta. Não reescrever os commits antigos.
