# Diário de aprendizado

## Etapa 0: preparar (22/12/2026)

### O que foi feito

- Conferência das ferramentas: Python 3.14.3, Git 2.47.1 e GitHub CLI 2.105.0.
- Criação do ambiente virtual em `.venv`.
- Criação do `.gitignore` e do `README.md`.
- Início do repositório Git e preparação do primeiro commit.

### Conceitos novos

- **Git e GitHub:** o Git guarda a história do projeto no computador. O GitHub guarda uma cópia na internet.
- **Commit e push:** o commit registra uma versão no computador. O push envia os commits para o GitHub.
- **Ambiente virtual:** uma instalação de Python só deste projeto, para as bibliotecas não entrarem em conflito com as de outros.
- **`.gitignore`:** a lista do que o Git não deve registrar. Não retira o que já foi registrado antes.

### Como eu explicaria numa entrevista

> Comecei pela base: isolei as dependências num ambiente virtual e coloquei o projeto sob controle de versão desde o primeiro dia. Defini no `.gitignore` o que não podia ser publicado, como senhas, e revisei a lista de arquivos antes do primeiro envio, porque o repositório é público e o que entra no histórico é difícil de retirar.

## Etapa 1: primeiro coletor (22/12/2026)

### O que foi feito

- Mudança do projeto para uma pasta fora do OneDrive.
- Leitura do `robots.txt` (libera tudo) e da política de privacidade da U.Porto. Não encontramos termos de uso específicos do Apply.
- Coletor `coletores/porto.py`: 49 vagas em 22/12/2026 (20 bolsas, 15 de docência, 8 contratos e 6 de outro tipo).
- 8 testes com páginas salvas.

### Conceitos novos

- **Coletor (scraper):** programa que visita uma página e extrai os dados.
- **HTML e JSON:** o HTML serve para mostrar a página. O JSON é um formato de dados. A página do Porto traz os dois, e lemos o JSON porque ele inclui a data de abertura.
- **Paginação:** a lista vem em partes de 30 vagas, então é preciso percorrer todas as páginas.
- **Cache:** cópia temporária que o site guarda para responder mais depressa. As cópias de cada página têm idades diferentes, e por isso uma vaga podia se repetir e outra faltar.
- **Teste automático:** código que confere outro código. Usa páginas salvas para não depender do site.

### Decisões

- O coletor não abre a página de cada vaga, porque ela traz nomes do júri. Por isso, o grau exigido fica "desconhecido".
- Zero vagas gera erro. Se faltarem vagas em relação ao total anunciado, o coletor espera, lê de novo e avisa se a diferença continuar.
- A área é o texto do próprio site. A classificação fica para a etapa 5.

### Como eu explicaria numa entrevista

> Meu primeiro coletor lê as vagas da Universidade do Porto e entrega um formato comum. Comparei o que li com o total que o site anuncia e descobri que faltava uma vaga. A causa era o cache: cada página da lista tinha uma idade diferente. Passei a remover repetidas pelo identificador, a conferir o total e a repetir a leitura quando ele não bate. Também deixei de fora a página que traz nomes do júri, para não recolher dados pessoais.

## Etapa 2: formato comum e banco (22/12/2026)

### O que foi feito

- `coletores/comum.py`: o formato comum e a validação que toda vaga precisa passar.
- `banco.py`: banco SQLite com as tabelas `vagas`, `fontes` e `coletas`.
- `coletar.py`: um só comando coleta todas as fontes e guarda no banco.
- 49 vagas do Porto carregadas. Rodar de novo não duplicou nenhuma.
- 19 testes no total, e uma simulação do dia seguinte numa cópia do banco.

### Conceitos novos

- **SQLite:** banco de dados num único arquivo, sem servidor.
- **Chave primária:** coluna que identifica cada linha e não se repete. Aqui, é o `id` da vaga.
- **Upsert:** insere se a linha é nova e atualiza se já existe (`ON CONFLICT DO UPDATE`).
- **Idempotência:** rodar duas vezes dá o mesmo resultado que rodar uma.
- **Transação:** um conjunto de mudanças que entra inteiro ou não entra.
- **Gatilho (trigger):** regra que o banco executa sozinho. O nosso recusa qualquer `DELETE` de vaga.
- **NULL:** a forma de o banco dizer "não sabemos".

### Decisões

- Guardamos também os arquivos brutos de cada dia. O banco fica com a versão mais recente da vaga; os brutos mostram como ela era antes, por exemplo antes de um prazo prorrogado.
- A tabela `coletas` separa "a vaga saiu do site" de "nesse dia a coleta falhou".
- O banco vai para o GitHub. Se crescer demais, revemos na etapa 4.

### Como eu explicaria numa entrevista

> Modelei o banco para preservar o histórico. Cada coleta faz um upsert: vagas novas entram, as conhecidas têm a última data atualizada e as que saíram do site permanecem. A carga é idempotente, então posso repeti-la sem duplicar. A regra de nunca apagar está num gatilho do próprio banco, e não só no código. Também registro cada coleta, para não confundir uma falha do robô com o encerramento de uma vaga.

## Etapa 3: Lote 1 completo (22/12/2026)

### O que foi feito

- `coletores/apply.py`: um só coletor para Porto e Coimbra, que usam o mesmo sistema.
- `coletores/diario_republica.py`: lê o RSS do dia e fica só com aberturas de concurso no ensino superior e na investigação.
- `coletores/fct.py`: concursos abertos de bolsas e de emprego científico.
- 107 vagas no banco: 52 de Coimbra, 49 do Porto, 6 do Diário da República e 0 da FCT.
- 34 testes.

### Conceitos novos

- **RSS:** arquivo em XML que um site publica para ser lido por programas.
- **Expressão regular:** padrão de busca em textos. Usamos para separar "abre concurso" de "nomeia alguém".
- **Reaproveitar código:** o que muda entre Porto e Coimbra são só dados (nome, cidade, endereço).
- **Falso positivo e falso negativo:** aceitar um ato que não é vaga, ou perder um que é.

### Decisões

- Zero vagas é aceito na FCT e no Diário da República, onde é normal. No Porto e em Coimbra continua a ser erro.
- Na FCT, financiamento de projetos não é vaga e fica de fora.
- O Diário da República traz nomes de pessoas. Filtramos antes de gravar, e o RSS original não vai para o repositório.

### Limites conhecidos

- O RSS só tem a edição do dia: dia sem coleta é dia perdido.
- O RSS não informa o prazo. E "última vez visto" ali é o dia da publicação, não o fim da vaga.
- As regras do Diário foram conferidas com uma única edição. Rever quando houver mais dias.
- A mesma vaga pode vir do Diário e da universidade (3 casos em 22/12). Resolver na etapa 5.

### Como eu explicaria numa entrevista

> Integrei quatro fontes com formatos diferentes: JSON dentro de HTML, RSS e HTML comum. No Diário da República, só 6 dos 274 atos do dia interessavam, então criei regras de texto e conferi à mão o que elas aceitavam e recusavam. Também distingui um zero legítimo de um site quebrado: na FCT, antes de aceitar zero, o coletor confirma que a página ainda tem a estrutura esperada.

## Etapa 4: automatizar (22/12/2026)

### O que foi feito

- `.github/workflows/coleta.yml`: coleta todos os dias às 13h17 UTC e guarda os dados no repositório.
- `.github/workflows/testes.yml`: roda os testes a cada mudança no código.
- Modo `--teste` em `coletar.py`: visita os sites sem gravar no histórico.

### Conceitos novos

- **GitHub Actions:** computador temporário do GitHub que segue uma receita (workflow).
- **YAML:** formato de texto da receita. Os espaços no início da linha fazem parte do sentido.
- **Cron:** forma de escrever horários. `17 13 * * *` é "todos os dias às 13h17".
- **Integração contínua:** testar o código automaticamente a cada envio.
- **git pull:** traz para o computador o que há de novo no GitHub.

### Decisões

- Se uma fonte falhar, as outras são guardadas, e a coleta fica marcada como falha para o GitHub avisar.
- Só o GitHub grava no histórico. Um banco SQLite alterado em dois lugares gera um conflito difícil de resolver.
- Os testes não travam a coleta diária: um teste quebrado não pode custar um dia de dados.

### Como eu explicaria numa entrevista

> Automatizei a coleta com o GitHub Actions. A tarefa roda todos os dias, tolera a falha de uma fonte sem perder as outras e me avisa quando algo quebra. Defini um único lugar que escreve no banco, para evitar conflitos, e criei um modo de teste que percorre o caminho inteiro sem tocar no histórico.

## Etapa 5: limpar e classificar (22/12/2026)

### O que foi feito

- `limpeza.py`: regras de área, de vaga técnica e de vaga repetida.
- Tabelas `classificacao` e `vaga_areas`, e a visão `observatorio`.
- Das 107 vagas do banco, 93 ficam no observatório: 60 bolsas, 18 de docência e 15 contratos. Saíram 13 técnicas e 1 repetida.
- Conferência de todos os textos de área, um a um. 51 testes no total.

### Conceitos novos

- **Dado original e dado derivado:** o original é o que a fonte publicou e não muda. O derivado é calculado por nós e pode ser refeito.
- **Relação de muitos para muitos:** uma vaga tem várias áreas e uma área tem várias vagas. Por isso as áreas ficam numa tabela à parte.
- **Visão (view):** consulta guardada no banco com um nome, que se usa como se fosse uma tabela.
- **Normalizar texto:** tirar acentos e maiúsculas antes de comparar.

### Decisões minhas

- Usar as 6 áreas da OCDE, para comparar com outras estatísticas de ciência.
- Contar a vaga em todas as áreas que ela aceita.
- Deixar as vagas técnicas de fora.

### Limites conhecidos

- A soma das áreas passa do total de vagas. No balanço, dizer sempre "vagas que aceitam a área X".
- As regras reconhecem palavras, não o sentido. Fontes novas vão trazer termos que ainda não estão nelas.
- Repetidas só são reconhecidas quando o Diário cita a referência da vaga.

### Como eu explicaria numa entrevista

> Separei os dados originais dos derivados. A classificação por área é recalculada a cada coleta, então posso melhorar uma regra e aplicá-la a todo o histórico. Escolhi a classificação da OCDE para os resultados serem comparáveis e modelei a relação entre vagas e áreas como muitos para muitos, porque muitas bolsas aceitam várias formações. Conferi os resultados lendo os textos, e não só pelos testes.

## Etapa 6: site (22/12/2026)

### O que foi feito

- `gerar_site.py`: escolhe no banco as vagas ainda abertas e gera `site/dados.json`.
- `site/`: página de vagas, com busca e filtros, e página "Fontes cobertas".
- `.github/workflows/publicar.yml`: publica o site depois de cada coleta.
- Site publicado em https://camilacostaf.github.io/observatorio-investigacao/. A primeira tentativa falhou porque um passo procurou o pacote antes de o GitHub o registrar; repetir resolveu, e uma pausa evita que volte a acontecer.
- Testes no navegador, em tela grande e de celular, e 59 testes automáticos no total.

### Conceitos novos

- **Site estático:** arquivos prontos, sem servidor nem banco por trás. É barato, rápido e difícil de invadir.
- **HTML, CSS e JavaScript:** o conteúdo, a aparência e o comportamento da página.
- **JSON:** formato de texto que leva os dados do Python para o JavaScript.
- **Parâmetros no endereço:** `?area=...&vinculo=bolsa` guarda a pesquisa, que pode ser enviada a outra pessoa.
- **GitHub Pages:** serviço gratuito que publica sites estáticos.

### Decisões

- As vagas vêm agrupadas por prazo, porque é o que decide se dá tempo de concorrer.
- O navegador confere de novo a data de hoje em Lisboa: uma vaga vencida some mesmo que o arquivo seja de ontem.
- Vaga que sai da lista da universidade sai do site. O banco guarda as duas situações.
- Os textos dos outros sites entram só como texto, nunca como código da nossa página.
- Sem cookies, rastreadores ou fontes externas.

### Como eu explicaria numa entrevista

> O site é estático: um script lê o banco, aplica as regras do que está aberto e gera um JSON, e o JavaScript filtra no navegador. Não há servidor para manter. Tratei os textos coletados como não confiáveis, para nenhum virar código na página, e fiz os filtros ficarem no endereço, para as pesquisas serem partilháveis.

## Etapa 7, parte 1: Iscte e IHC (22/12/2026)

### O que foi feito

- `coletores/iscte.py`: um código para os dois portais do Iscte (universidade e centros de investigação).
- `coletores/ihc.py`: Instituto de História Contemporânea.
- `limpeza.py`: liga o edital do Diário da República à mesma vaga no site do Iscte.
- 73 testes no total. Em 22/12/2026 as três fontes novas tinham zero vagas abertas.

### Conceitos novos

- **Internet Archive:** guarda cópias antigas de páginas. Serviu para testar com vagas abertas de julho, já que em dezembro não havia nenhuma.
- **Accept-Language:** parte do pedido que diz em que idioma queremos a página. Sem ela, o Iscte podia responder em inglês e o coletor não entenderia.
- **Falhar de propósito:** secção ou texto desconhecido interrompe a coleta daquela fonte. É melhor receber um aviso do que classificar errado durante meses.
- **Certificado e erro 403:** o CIES tem o certificado inválido e o CRIA recusa robôs. Não contornamos nenhum dos dois.

### Decisões

- Só entram vagas abertas. As encerradas que o Iscte continua a mostrar ficam de fora, porque nunca as vimos abertas e tornariam a comparação entre fontes injusta.
- "Bolsa de interessados" é uma lista para contratar, por isso conta como contrato, e não como bolsa.
- Zero vagas é aceito, desde que a página continue a ter a estrutura conhecida.

### Limites

- O texto "Prazo de candidaturas até" no portal dos centros é uma suposição: só vimos ali a versão em inglês de uma vaga aberta. Se for diferente, a coleta avisa.
- O prazo do IHC foi testado com uma vaga real e uma variação.

### Como eu explicaria numa entrevista

> Quando acrescentei fontes sem nenhuma vaga aberta no dia, usei cópias arquivadas da página para testar o caso que importava. E distingui "zero vagas" de "o site mudou", conferindo a estrutura da página antes de aceitar o zero.

## Etapa 7, parte 2: Minho e CECS (22/12/2026)

### O que foi feito

- `coletores/minho.py`: portal de recrutamento da Universidade do Minho (docentes e investigadores).
- `coletores/cecs.py`: vagas que o CECS anuncia nas suas notícias. Entrou uma bolsa, com prazo em 20/01/2027.
- Pessoal técnico do Minho e do Iscte sai pela categoria da própria fonte, e não só pelas palavras do título.
- 86 testes no total.

### Conceitos novos

- **API:** endereço que devolve os dados organizados (em JSON), sem a página à volta. O WordPress oferece uma de origem. É mais estável do que ler HTML.
- **Cadeia de certificados:** o certificado de um site é assinado por uma entidade, que é assinada por outra em que o computador confia. O CECS não envia o elo do meio. Juntámos esse elo público ao projeto e a verificação continua ligada.
- **Conferir por uma fonte independente:** a Plataforma 9 citava uma bolsa do DINÂMIA'CET até 20/12. Ela estava no portal do Iscte com o mesmo prazo, sinal de que o coletor lê o lugar certo.

### Decisões

- "Até 20 de janeiro", numa notícia de dezembro, é janeiro do ano seguinte: o primeiro dia com essa data depois da publicação.
- Anúncio do CECS sem prazo legível fica com o prazo vazio e sai depois de 30 dias.
- O Minho mostra quantos processos existem. Se o número não bater com os cartões lidos, a coleta avisa.

### Limites

- Só vimos um processo no portal do Minho, técnico e já fechado. O teste de investigador usa esse cartão com o texto de um aviso real do Diário.
- As bolsas da maior parte dos centros do Minho ainda não são coletadas.

### Como eu explicaria numa entrevista

> Um site falhava na verificação do certificado. Em vez de desligar a verificação, que é o atalho comum, examinei a cadeia, vi que faltava o certificado intermediário e incluí-o. Depois confirmei que certificados falsos continuavam a ser recusados.

## Etapa 7, parte 3: quatro centros do Minho (22/12/2026)

### O que foi feito

- `coletores/minho_centros.py`: Algoritmi, Lab2PT, CBMA e CIPsi, com 5 vagas abertas neste dia.
- `limpeza.py`: o mesmo contrato do Minho no portal, no site do centro e no Diário conta uma vez só. As regras de área passaram a reconhecer termos em inglês.
- 102 testes no total.

### Conceitos novos

- **Função como parâmetro:** os quatro centros partilham tudo, menos a leitura da página. Cada um entrega a sua função de leitura à mesma classe `Centro`.
- **`yield`:** a função entrega um anúncio de cada vez, sem montar a lista toda.
- **`git pull --rebase`:** traz os commits do robô e põe o meu por cima. Um envio foi recusado porque o robô tinha gravado uma coleta entretanto; a recusa protege o histórico.

### Decisões

- O prazo vale mais do que a etiqueta: o CIPsi mantinha "Aberto" em dois concursos já terminados.
- Uma bolsa anunciada que só abre daqui a dias entra no dia da abertura.
- A descrição do CIPsi traz o nome do investigador responsável, por isso não é guardada nem está nas páginas de teste.
- O CEB bloqueia robôs de IA no robots.txt. Fica de fora até haver autorização.

### Como eu explicaria numa entrevista

> Quatro sites diferentes, um só coletor: separei o que varia (ler a página) do que é igual (pausa, validação, formato). E não confiei na etiqueta "Aberto" de um deles, porque comparei com o prazo e vi que estava desatualizada.

## Etapa 7, parte 4: Universidade de Lisboa e Técnico (22/12/2026)

### O que foi feito

- `coletores/ulisboa.py`: docentes, investigadores e bolseiros do portal da universidade.
- `coletores/tecnico.py`: bolsas do Instituto Superior Técnico.
- `coletar.py`: segunda tentativa para as fontes que falharem.
- Entraram 11 vagas abertas: 10 de docência e 1 bolsa. São 115 testes no total.

### Conceitos novos

- **Falha passageira:** no mesmo dia, o CBMA e o Algoritmi falharam uma vez cada um no GitHub e funcionaram logo depois. Quanto mais fontes, mais provável é que alguma falhe.
- **Nova tentativa (*retry*):** repetir só o que falhou, depois de uma espera e um número fixo de vezes. Sem limite, seria insistir num site com problemas.
- **Crawl-delay:** linha do robots.txt que diz quantos segundos esperar entre pedidos. A ULisboa pede 10, por isso a visita leva dois minutos.
- **Aviso útil:** o erro passou a dizer o título e o tamanho da página recebida. Antes só dizia que algo estava errado.

### Decisões

- O número do edital liga a vaga da ULisboa à mesma vaga no Diário da República.
- A área é lida antes de "do Departamento de...", para o nome do departamento não a contaminar.
- O nome do responsável, na tabela do Técnico, não é guardado.
- A NOVA ficou para depois: duas das suas listas não mostram o prazo, e não o vamos inventar.

### Como eu explicaria numa entrevista

> Com 15 fontes, falhas de rede deixaram de ser exceção. Em vez de aceitar um dia perdido, repito só as fontes que falharam, uma vez, depois de um minuto. E melhorei a mensagem de erro para conseguir investigar pelo registro, sem ter de reproduzir o problema.

## Etapa 7, parte 5: NOVA FCT, UTAD e Beira Interior (22/12/2026)

### O que foi feito

- `coletores/nova_fct.py`: docentes e investigadores, na Caparica.
- `coletores/utad.py`: bolsas de investigação, em Vila Real.
- `coletores/ubi.py`: docentes e investigadores, na Covilhã.
- Entraram 22 vagas abertas: 14 bolsas da UTAD, 7 concursos da Beira Interior e 1 da NOVA FCT. São 126 testes no total.

### Conceitos novos

- **Página montada por JavaScript:** o HTML de Aveiro chega vazio, e o navegador busca as vagas depois. O nosso robô só lê o HTML, por isso não vê nada.
- **Escopo da validação:** exigir o formato certo só nos dados que vamos usar. Um erro de escrita num concurso de 2023 estava parando a coleta dos concursos de hoje.
- **Zero confirmado:** antes de aceitar que não há vagas, o coletor confere se o título ou o filtro da página continua lá.

### Decisões

- Aveiro fica à espera de autorização: o robots.txt bloqueia o endereço de onde vêm os dados.
- O Algarve fica à espera de uma decisão: o robots.txt recusa robôs de IA. O nosso não é um deles, mas vale perguntar.
- Na Beira Interior, lemos só as tabelas "a decorrer", como a própria página as separa.

### Como eu explicaria numa entrevista

> Um erro de digitação num registro antigo derrubava a coleta inteira. Em vez de afrouxar a validação, mudei onde ela se aplica: rigor total nos concursos abertos, e os encerrados nem são lidos.

## Etapa 7, parte 6: Évora, Açores e Universidade Aberta (22/12/2026)

### O que foi feito

- `coletores/uevora.py`: bolsas de investigação.
- `coletores/uac.py`: docentes, investigadores e bolsas dos Açores.
- `coletores/apply.py`: a Universidade Aberta entrou com poucas linhas, porque usa o mesmo sistema do Porto.
- Entraram 5 vagas abertas: 3 dos Açores, 1 de Évora e 1 da Aberta. São 136 testes no total.

### Conceitos novos

- **Reaproveitar código:** a Aberta precisou só de um nome, uma cidade e um endereço. Separar o que muda (os dados da universidade) do que não muda (a leitura) compensou agora.
- **Pedido em dois tempos:** a página de Évora chega sem lista, e o navegador faz uma segunda chamada (POST). O coletor faz os mesmos dois pedidos. Em Aveiro não podemos, porque o robots.txt bloqueia o endereço.
- **Validação cruzada:** comparar dois campos para achar um erro. Nos Açores, um concurso publicado em novembro de 2026 tinha prazo em janeiro de 2026.

### Decisões

- Prazo impossível fica vazio e gera aviso. É quase certo que seja 2027, mas quase certo não é dado.
- A cidade só é preenchida nos Açores quando o anúncio diz o campus, porque há três.
- A Madeira fica pendente: as notícias chegam ao robô sem texto e sem prazo.

### Como eu explicaria numa entrevista

> Encontrei um prazo onze meses anterior à própria publicação. Em vez de corrigir por suposição, criei uma regra que compara as duas datas, deixa o campo vazio e avisa. O erro fica visível e o dado publicado continua confiável.

## Etapa 7, parte 7: primeiros politécnicos (22/12/2026)

### O que foi feito

- `coletores/leiria.py`, `coletores/politecnica_lisboa.py` e `coletores/politecnica_coimbra.py`.
- Entraram 12 vagas abertas: 5 de Leiria, 3 de Lisboa e 4 de Coimbra. São 150 testes no total.

### Conceitos novos

- **Texto semiestruturado:** em Coimbra não há tabela, só parágrafos. O código de cada concurso (PRBI/30/2026) serve de marco: tudo até ao código seguinte pertence a ele.
- **Conferir a contagem:** a página tinha 72 códigos e o coletor lia 69 concursos. Nenhum teste falhava. Só comparar os dois números mostrou que três estavam colados ao anterior.
- **Chave composta:** em Coimbra o mesmo código volta quando o concurso reabre, então o id junta código e data de abertura.

### Decisões

- Concurso revogado não aparece como aberto.
- Em Lisboa, vaga sem prazo fica de fora: muitas só têm o júri nomeado, e não dá para saber quais já abriram.
- Usamos os nomes atuais. Os quatro politécnicos passaram a universidades, e isso importa para o balanço: a categoria mudou, não as instituições.

### Como eu explicaria numa entrevista

> Meus testes passavam, mas a página tinha 72 concursos e eu lia 69. Descobri porque comparo sempre o total da fonte com o total lido. Três registros usavam outra pontuação e estavam sendo absorvidos pelo anterior, sem nenhum erro visível.

## Etapa 7, parte 8: Bragança, Viana do Castelo e Setúbal (22/12/2026)

### O que foi feito

- `coletores/politecnica_braganca.py`, `coletores/politecnica_viana.py` e `coletores/politecnica_setubal.py`.
- Entraram 20 vagas abertas: 14 de Bragança e 6 de Viana. Setúbal não tinha vagas nossas. São 163 testes no total.

### Conceitos novos

- **JSON e API:** a página de Bragança chega vazia e pede a lista à parte, já em campos com nome (`dataFim`, `carreira`). É mais seguro do que ler HTML, porque não depende do visual da página.
- **Cadeia de certificados:** um site prova quem é com um certificado assinado por outro, até chegar a uma autoridade conhecida. Setúbal esquece de enviar o do meio. Guardamos esse certificado público, e a verificação continua ligada.
- **O ambiente faz parte do teste:** o coletor da politécnica de Coimbra funciona no computador e falhou no GitHub, porque o site não respondeu a ele.

### Decisões

- Nas bolsas de Viana, o título usa a área e a referência, não o projeto: uma delas traz por engano o texto de outro projeto.
- Porto e Viseu ficam por fazer: publicam vagas sem prazo.
- O coletor de Setúbal interrompe se encontrar um formato novo, porque ainda não vimos lá uma vaga de docência.

### Como eu explicaria numa entrevista

> Um coletor passou em todos os testes e falhou na produção, porque o site não respondia ao servidor do GitHub. As outras fontes foram gravadas na mesma, e o aviso apareceu no registro. Testar o código não substitui observar onde ele roda.

## Etapa 7, parte 9: Santarém, Castelo Branco, Guarda, Cávado e Ave (22/12/2026)

### O que foi feito

- `coletores/politecnica_santarem.py`, `coletores/politecnica_castelo_branco.py`, `coletores/politecnica_guarda.py` e `coletores/politecnica_cavado_ave.py`.
- Entraram 4 vagas abertas: 2 do Cávado e Ave, 1 de Santarém e 1 de Castelo Branco. A Guarda não tinha nenhuma. São 178 testes no total.
- A politécnica de Coimbra respondeu ao GitHub na segunda coleta oficial.

### Conceitos novos

- **HTML malformado:** no Cávado e Ave as etiquetas fecham fora de ordem, e o BeautifulSoup via as listas vazias. A saída foi cortar o texto em cada título de concurso e ler cada pedaço à parte.
- **Reaproveitar código:** a Guarda usa o mesmo sistema de Leiria, então o coletor importa de lá a leitura das datas.
- **Testar em outra data:** o coletor recebe o dia como parâmetro. Dá para perguntar o que ele leria em julho e conferir formatos que hoje não têm vaga aberta.

### Decisões

- Bolsa já anunciada, mas com candidaturas a partir de amanhã, só entra amanhã.
- Prazo prorrogado: vale a data mais tarde.
- Beja fica por fazer (o prazo só está nos PDF). Portalegre e Tomar dependem de autorização ou de decisão.

### Como eu explicaria numa entrevista

> A página tinha dezenas de vagas e o leitor de HTML devolvia zero, porque as etiquetas estavam fora de ordem. Em vez de confiar na estrutura, usei um marco que não falhava, o título de cada concurso, e testei com datas passadas para cobrir formatos que não apareciam naquele dia.

## Etapa 7, parte 10: centros e laboratórios (22/12/2026)

### O que foi feito

- `coletores/inesc_tec.py`, `coletores/inesc_id.py`, `coletores/i3s.py`, `coletores/gimm.py` e `coletores/ieeta.py`.
- 36 vagas abertas: 16 do INESC TEC, 11 do i3S, 5 do INESC-ID, 2 do GIMM e 2 do IEETA. Nenhuma estava no banco. São 195 testes no total.
- As politécnicas de Coimbra e do Cávado e Ave falharam na primeira coleta do GitHub e responderam numa coleta seguinte.

### Conceitos novos

- **Mapa do site (sitemap):** um arquivo que o próprio site publica para os robôs, com o endereço de cada página. No INESC TEC a lista está bloqueada, mas o mapa é oferecido.
- **Critério de parada:** o mapa tem 1041 vagas desde 2024. Lemos da mais nova para trás e paramos após 45 vencidas seguidas.
- **Medir antes de fixar um limite:** comecei com 15, depois 30, e as duas margens eram um palpite. A medição mostrou uma vaga aberta atrás de 41 vencidas.
- **Site de mentira nos testes:** `MockTransport` responde no lugar do site. Assim testamos quando o coletor para, sem internet.

### Decisões

- Dos contratos dos centros, só entram os de investigação. Gestores, técnicos e assistentes ficam de fora.
- Prazo no ano 4216 (INESC-ID) fica vazio, com aviso no registro.
- No GIMM, vaga sem prazo na lista fica de fora: duas das três que abrimos tinham vencido em maio.
- ITQB e Ipatimup ficam por fazer: as páginas não mostram as vagas a um robô simples.

### Como eu explicaria numa entrevista

> Precisava ler só as vagas abertas entre mais de mil, sem sobrecarregar o site. Usei a numeração sequencial e um critério de parada. O primeiro limite parecia bom e perdia uma vaga em dezesseis. Só descobri porque medi além do ponto onde o programa parava.

## Etapa 7, parte 11: LIP e laboratórios do Estado (22/12/2026)

### O que foi feito

- `coletores/lip.py`, `coletores/ipma.py`, `coletores/iniav.py` e `coletores/insa.py`.
- Entraram 6 vagas abertas: 3 do INSA, 2 do LIP e 1 do IPMA. O INIAV não tinha nenhuma nesse dia. São 210 testes no total.

### Conceitos novos

- **JSON dentro do HTML:** a página do LIP traz os concursos num bloco de dados que o navegador usa para desenhar a lista. Lemos esse bloco em vez do visual.
- **RSS incompleto:** o IPMA oferece um RSS de bolsas, mas sem o prazo. Formato mais simples não serve se falta o campo essencial.
- **Contagem como prova:** no IPMA, o coletor compara quantos prazos há na página com quantos anúncios leu. Se diferirem, interrompe.

### Decisões

- A área das vagas do LIP só entra quando o anúncio a diz. É um laboratório de física, mas tem bolsas de informática e de ciências sociais computacionais.
- INL e LNEG bloqueiam robôs de IA: ficam à espera de decisão. LNEC e Champalimaud ficam por fazer.

### Como eu explicaria numa entrevista

> Seria fácil classificar tudo o que vem de um laboratório de física como Física. Olhei os anúncios e havia bolsas de ciência de dados sobre temas políticos. Preferi deixar "a confirmar" a criar um erro que ninguém ia notar no balanço.

## Etapa 7, parte 12: privadas e fundações (22/12/2026)

### O que foi feito

- `coletores/lusofona.py`, `coletores/catolica_iep.py` e `coletores/fundacoes.py` (Gulbenkian e Fundação Oriente).
- Entrou 1 vaga aberta, da Gulbenkian. As outras três fontes não tinham vagas nossas abertas nesse dia. As bolsas da Fundação Oriente abrem em 1 de janeiro.
- O INSA saiu da coleta diária: o site recusou os pedidos do GitHub. A "la Caixa" também recusou o robô. São 228 testes e 43 fontes no total.

### Conceitos novos

- **Erro 403:** o servidor entendeu o pedido e recusou-o. É diferente de um site lento (tempo esgotado), que merece nova tentativa.
- **O robots.txt não é tudo:** ele diz o que o dono permite, mas o servidor pode recusar na mesma. Valem as duas respostas, e a recusa ganha.
- **A mesma página responde diferente conforme quem pede:** o INSA respondeu ao meu computador e recusou o GitHub. Testar só no computador não chega.
- **Função que cria coletores:** as fundações diferem só nos programas e na forma de escrever as datas, por isso partilham o resto do código.

### Decisões

- Concursos internos de promoção da Lusófona ficam de fora, porque só aceitam quem já trabalha lá.
- Das fundações, só entram bolsas de investigação em Portugal. Ficam de fora as de estudo, artes e estadias no estrangeiro.

### Como eu explicaria numa entrevista

> Dois sites recusaram o robô, apesar de o robots.txt permitir. Seria possível disfarçá-lo de navegador, mas preferi desligar essas fontes, registrar o motivo e pedir autorização.

## Etapa 7, parte 13: bolsas das faculdades de Lisboa (22/12/2026)

### O que foi feito

- `coletores/ulisboa_faculdades.py`, com cinco fontes: Letras, Instituto de Educação, IGOT, Medicina e Psicologia.
- Entraram 2 bolsas abertas, as duas do IGOT. São 245 testes e 48 fontes no total.
- NOVA FCSH, ICS-ULisboa, CES e ISCSP foram conferidos e continuam por fazer: ou não mostram prazo, ou não tinham vagas.

### Conceitos novos

- **Uma função para ler, outra para decidir:** cada faculdade tem a sua função que só lê a página. As regras (é bolsa? está aberta hoje?) ficam num lugar só, iguais para todas.
- **`yield`:** a função entrega um anúncio de cada vez, em vez de montar a lista inteira antes de devolver.
- **Data incompleta:** em "20 de dezembro a 5 de janeiro de 2027", o ano da abertura não está escrito. Se a abertura ficar depois do prazo, só pode ser do ano anterior.

### Decisões

- Das faculdades, só lemos bolsas. Os docentes já vêm do portal central, e ler dos dois lados contaria a mesma vaga duas vezes.
- As bolsas do IGOT ficam com a área "a confirmar": geografia humana é ciência social, geografia física é ciência natural, e a lista não diz qual é.

### Como eu explicaria numa entrevista

> O portal central da universidade parecia completo, mas nenhuma das bolsas das faculdades estava lá. Comparei as duas listas antes de programar, e por isso acrescentei só o que faltava, sem duplicar.

## Etapa 8, parte 1: primeiros números do observatório (22/12/2026)

### O que foi feito

- Pasta `consultas/`, com cinco perguntas em SQL, uma por arquivo.
- `observatorio.py`, que roda as consultas por trimestre, e a página `site/numeros.html`, com quatro gráficos e as tabelas.
- Primeiro retrato, com 215 vagas: 143 bolsas (66,5%), 53 de docência (24,7%) e 19 contratos (8,8%). Engenharia aceita 12 dos 19 contratos.
- Mediana de dias para concorrer: 17 nas bolsas, 21 nos contratos e 47 na docência.
- São 267 testes no total. Conferi os totais e as medianas também em Python, sem SQL, e deram iguais.

### Conceitos novos

- **`GROUP BY`:** junta as linhas com o mesmo valor e faz uma conta por grupo.
- **`WITH`:** dá nome a um resultado intermediário, para ler a consulta por passos.
- **Função de janela (`ROW_NUMBER() OVER`):** numera as linhas dentro de cada grupo sem as juntar. É como achamos a vaga do meio.
- **Mediana:** o valor que fica no meio. Um concurso de 60 dias puxa a média para cima, mas quase não mexe na mediana.
- **Função Python dentro do SQL:** `tipo_de_instituicao()` foi escrita em Python e usada na consulta.
- **Viés de estoque:** quem olha num dia só vê mais as vagas que ficam abertas muito tempo.

### Decisões

- Não fiz gráfico de grau exigido (desconhecido em quase todas) nem de cidade (falta em cerca de um terço).
- Os politécnicos são agrupados pela origem, não pelo nome atual.
- Os gráficos são HTML e CSS simples, sem biblioteca.

### Como eu explicaria numa entrevista

> O primeiro gráfico dizia que dois terços das vagas são bolsas. Antes de publicar, perguntei o que poderia enganar: a docência fica aberta 47 dias e as bolsas 17, então num retrato de um dia a docência aparece mais do que devia. Escrevi isso na própria página.

## Etapa 8, parte 2: comparar trimestres (22/12/2026)

### O que foi feito

- `consultas/comparacao.sql`: compara as vagas novas de dois trimestres seguidos.
- Na página Números, a secção da comparação fica escondida até haver dois trimestres completos. A primeira será entre o 1.º e o 2.º trimestre de 2027.
- A página agora diz quantas vagas já estavam abertas quando a fonte entrou. Hoje são todas: 215 de 215.
- São 272 testes. Tirei cada regra da consulta, uma de cada vez, e em todos os casos um teste falhou.

### As regras da comparação

1. A fonte entrou antes do primeiro trimestre. Assim, as vagas que já estavam abertas ficam fora.
2. A fonte nunca ficou mais de 7 dias seguidos sem coleta. Uma falha nossa pareceria queda de vagas.
3. Os dois trimestres já terminaram.
4. Se a vaga está em duas fontes, conta uma vez, mesmo que só uma delas seja comparável.

### Conceitos novos

- **Estoque e fluxo:** estoque é o que está aberto hoje; fluxo é o que surge num período. Só o fluxo permite falar em aumento ou queda.
- **`LAG`:** olha para a linha anterior. Serve para medir os dias entre uma coleta e a seguinte.
- **`HAVING`:** filtra grupos depois da conta. O `WHERE` filtra linhas antes dela.
- **Teste de mutação:** estragar o código de propósito para ver se algum teste percebe.

### Limite conhecido

O Diário da República só mostra a edição do dia. Uma falha de um dia perde os avisos desse dia, mesmo dentro do limite de 7.

### Como eu explicaria numa entrevista

> Quando uma fonte nova entrava, o aviso que já tínhamos do Diário da República passava a ser marcado como repetido dela. Se eu excluísse a fonte nova da comparação, a vaga sumia e parecia uma queda. Resolvi contando a vaga pela primeira fonte comparável que a mostrou, e escrevi um teste para esse caso.

## Etapa 7, parte 14: pedidos de autorização (22/12/2026)

### O que foi feito

- Nove pedidos de autorização, um por instituição: INSA, "la Caixa", Aveiro, Portalegre, Algarve, Tomar, CEB, LNEG e INL. Estão num arquivo que não vai para o GitHub. O envio é meu.
- Cada pedido diz o motivo certo: o servidor recusou, o robots.txt proíbe, ou só bloqueia robôs de IA.
- Procurei os contactos no gov.pt, em documentos oficiais e na busca. Não usei o nosso robô nos sites que o limitam.

### Conceitos novos

- **Pedir em vez de contornar:** a autorização por escrito dá mais segurança do que um acesso disfarçado, que pode ser cortado a qualquer momento.
- **`.gitignore` para correspondência:** nem tudo o que está na pasta do projeto deve ser público.

### Como eu explicaria numa entrevista

> Nove instituições recusavam ou limitavam robôs. Preparei um pedido para cada uma, a dizer o que o programa recolhe, com que frequência e o que não guarda, e deixei essas fontes desligadas até haver resposta.

## Etapa 7, parte 15: CES e ICS-ULisboa (22/12/2026)

### O que foi feito

- Coletores do CES e do ICS-ULisboa. Hoje os dois estão sem vagas, e a coleta real leu zero, como as páginas dizem.
- Para saber como uma vaga aparece, usei versões antigas das páginas, guardadas pelo Internet Archive.
- O ISCSP ficou de fora: o prazo só está em PDF, numa pasta que o robots.txt bloqueia. Há um pedido escrito para lá também.
- São 50 fontes e 279 testes.

### Conceitos novos

- **Internet Archive:** guarda cópias antigas de páginas públicas. Serve para testar um coletor quando o site está vazio.
- **Resumo (hash):** transforma um título de 600 letras num código curto. O mesmo título dá sempre o mesmo código, e um diferente dá outro.
- **Um para um:** cada aviso do Diário só pode ser explicado por um contrato do ICS. Sem isso, um contrato esconderia vários avisos.

### Limite conhecido

O ICS não diz o número do aviso do Diário. Ligo os dois pela época em que surgiram (15 dias). O par pode trocar, mas a contagem fica certa.

### Como eu explicaria numa entrevista

> Dois sites importantes estavam sem vagas, e eu não tinha com que testar. Fui buscar versões antigas das páginas ao Internet Archive, escrevi o coletor com elas e pus avisos para o caso de o formato mudar.

## Etapa 7, parte 16: assistentes de investigação (22/12/2026)

### O que foi feito

- A regra comum dos centros passou a aceitar "assistente de investigação" e "research assistant". Antes, essas vagas entravam pelo Diário, pelo Porto e pelo Iscte, mas ficavam de fora em dez coletores.
- Em Coimbra, o tipo "Investigador de nível inicial" passou a ser contrato. Antes iria para "a confirmar".
- Visitei os sites para ver o efeito: hoje não havia nenhuma vaga dessas aberta. Os números não mudam, mas a regra fica igual em todas as fontes.

### Conceitos novos

- **Critério igual em todas as fontes:** se a mesma vaga conta numa fonte e não conta noutra, a comparação mede o nosso critério, e não o mercado.
- **Uma regra num só lugar:** o Iscte tinha a sua própria versão da regra. Agora todos usam a mesma.

### Como eu explicaria numa entrevista

> Percebi que um contrato de assistente de investigação era contado numa universidade e ignorado num laboratório. Passei a regra para um só lugar, testei com exemplos que devem e não devem entrar e medi o efeito nos sites reais: naquele dia, zero.

## Etapa 7, parte 17: Ciências, ISEP e Direito (22/12/2026)

### O que foi feito

- Três fontes novas: a Faculdade de Ciências da ULisboa, o ISEP (Politécnico do Porto) e o Lisbon Public Law, centro da Faculdade de Direito. São 53 no total.
- Num teste com os sites reais, trouxeram 15 vagas: 5 de Ciências, 10 do ISEP e nenhuma de Direito.
- O ISEG ficou por fazer: não tem uma lista única, e um dos centros está com o certificado de segurança vencido.
- A limpeza aprendeu palavras de área novas, como "Engineering" e "Cosmologia". Nenhuma das 229 vagas antigas mudou de área.

### Conceitos novos

- **JSON dentro da página:** o portal de Ciências manda os dados já organizados num atributo do HTML. É mais seguro ler dali do que do desenho da página.
- **Completar uma data sem ano:** o ISEP escreve "até 30 de dezembro". Usamos o ano que deixa a data mais perto do dia da coleta. Se escolhêssemos sempre a próxima data, um "30 de junho" esquecido na lista pareceria aberto por mais seis meses.
- **A palavra não basta:** a "Bolsa de Jovens Investigadores" de Direito é uma lista de consultores para chamar se houver trabalho. O site a põe em "Bolsas de Investigação", mas ela não é uma vaga.

### Como eu explicaria numa entrevista

> Um site publicava prazos sem o ano. Em vez de deixar o campo vazio ou supor o ano atual, defini uma regra explícita, a data mais próxima do dia da coleta, e testei os casos da virada do ano.

## Etapa 7, parte 18: docentes de Santarém (22/12/2026)

### O que foi feito

- Nova fonte: o portal de docentes da Universidade Politécnica de Santarém. São 54 fontes. Hoje não tem vagas.
- Na Guarda, uma "bolsa de recrutamento" de docentes deixaria de ser bem classificada: contaria como bolsa de investigação. Corrigido antes de acontecer.
- Viseu e Beja ficaram por fazer. Em Viseu, a lista de bolsas está vazia. Em Beja, o prazo só está dentro do edital em PDF.

### Conceitos novos

- **Reaproveitar código:** Santarém usa o mesmo sistema da Guarda. Em vez de copiar o coletor, a função passou a receber o nome e o endereço da instituição. Uma correção serve para as duas.
- **Aberto não quer dizer vaga:** o único processo aberto era a candidatura ao Título de Especialista, até 2028. É um título académico, e não um lugar para trabalhar.

### Como eu explicaria numa entrevista

> Duas instituições usavam o mesmo sistema, então transformei o que mudava entre elas em parâmetros. Ao testar com a página real, descobri que o único processo "aberto" não era uma vaga e criei uma regra para isso.

## Etapa 7, parte 19: Beja e a leitura de PDF (22/12/2026)

### O que foi feito

- Nova fonte: as bolsas da Universidade Politécnica de Beja. São 55 fontes. No teste com o site real, trouxe uma bolsa, aberta até 06/01/2027.
- O prazo só está no edital em PDF, então o robô passou a ler PDF.
- O edital também tem os nomes do júri. Ele é lido na memória, e só a unidade, a área e as datas são guardadas.

### Conceitos novos

- **pypdf:** biblioteca que tira o texto de um PDF. Só funciona quando o PDF tem texto. Num edital digitalizado, que é uma imagem, ela não acha nada, e o robô avisa em vez de inventar um prazo.
- **Juntar palavras cortadas:** no PDF, "Politécnica" pode vir como "Politéc- nica", por causa do fim da linha. O robô junta as duas partes antes de procurar a informação.
- **Limitar os pedidos:** a lista tem 64 bolsas, e cada uma custa dois pedidos com 10 segundos de espera. O robô só abre as que foram mexidas nos últimos 60 dias.

### Como eu explicaria numa entrevista

> O prazo de uma fonte só existia dentro de um PDF. Testei três editais antes de programar e descobri dois formatos de data. O robô lê o documento na memória, extrai só o necessário e descarta o resto, porque ali havia dados pessoais.

## Etapa 7, parte 20: ESE e ESS do Politécnico do Porto (22/12/2026)

### O que foi feito

- Duas fontes novas: as bolsas da Escola Superior de Educação e da Escola Superior de Saúde do Porto. São 57 fontes.
- No teste com os sites reais, a ESS trouxe uma bolsa e a ESE nenhuma. A ESE mostra duas em "Concursos abertos", mas os editais dizem que uma fechou em outubro e a outra em 2025.
- A leitura de PDF saiu do coletor de Beja para um arquivo comum, `coletores/editais.py`.
- Corrigida uma falha do coletor de Beja, que já estava no ar: um PDF protegido interromperia a coleta dessa fonte. Não chegou a acontecer.

### Conceitos novos

- **Texto sujo de PDF:** alguns editais devolvem "1 1 /202 6" em vez de "11/2026". O robô tira todos os espaços antes de procurar o prazo.
- **Identificador estável:** se o `id` levasse o prazo, uma prorrogação pareceria uma vaga nova e inflaria o balanço. Ele leva a data de abertura, que não muda.
- **O documento oficial vence a página:** quando a página diz "aberto" e o edital diz outra coisa, vale o edital.

### Como eu explicaria numa entrevista

> Um site listava como abertas bolsas que já tinham fechado. Passei a ler o prazo no documento oficial e juntei a leitura de PDF num módulo usado por três fontes, testado com frases reais de onze editais.

## Etapa 7, parte 21: bolsas da NOVA FCSH (22/12/2026)

### O que foi feito

- Fonte nova: as bolsas da Faculdade de Ciências Sociais e Humanas da NOVA. São 58 fontes.
- No teste com o site real vieram duas bolsas abertas: Ciência Política (IPRI) e Arqueologia (IEM). A página mostrava outras duas, que fecharam em 18/12.
- O CICS.NOVA fica coberto por essa página e pelo Diário da República. O Instituto de Sociologia do Porto continua sem página de vagas localizada.
- O nome "Universidade NOVA de Lisboa" passou a ser escrito igual em todas as fontes.

### Conceitos novos

- **Fonte que reúne outras:** uma página da faculdade cobre vários centros de uma vez. É menos código para manter do que um coletor por centro.
- **Sobreposição entre fontes:** as bolsas do IHC poderiam sair nas duas páginas. O coletor da faculdade as deixa de fora, para não contar duas vezes.
- **Nome padronizado:** "Nova" e "NOVA" seriam duas instituições diferentes numa contagem em SQL.

### Como eu explicaria numa entrevista

> Antes de escrever um coletor para cada centro de investigação, procurei a página que reunia todos. Depois tratei a sobreposição com uma fonte que já existia, para a mesma bolsa não ser contada duas vezes.

## Etapa 7, parte 22: docentes de Évora e da NOVA FCSH (22/12/2026)

### O que foi feito

- Três fontes novas: docentes de Évora, investigadores de Évora e docentes da NOVA FCSH. São 61 fontes.
- No teste com os sites reais, Évora trouxe três concursos de professor: Enfermagem, História da Arte e Matemática. As outras duas estavam sem vagas abertas.
- O portal da UTAD só mostrava técnicos e chefias. Os docentes dela continuam a vir do Diário da República, sem prazo.
- Os coletores de Leiria, da Guarda e de Santarém passaram a ler as páginas seguintes da lista. O sistema mostra cinco concursos por página, e um sexto teria ficado de fora.

### Conceitos novos

- **Dado calculado:** o edital de Évora diz "30 dias úteis a contar da publicação", sem a data final. O robô conta os dias, saltando fins de semana e feriados nacionais. Não é inventar, porque a regra está escrita, mas o site avisa que a data foi calculada.
- **Validar com dados independentes:** a NOVA FCSH publica a data final dos seus concursos. A minha conta acertou três deles, e por isso serve de teste.
- **Paginação:** uma lista com exatamente o tamanho de uma página merece desconfiança. Conferi a de Leiria, e eram mesmo cinco.

### Como eu explicaria numa entrevista

> Uma fonte não dava a data final, só a regra para chegar a ela. Escrevi o cálculo de dias úteis com feriados móveis e validei com prazos reais de outra universidade, antes de publicar qualquer data.

## Etapa 7, parte 23: prazo das vagas do Diário da República (22/12/2026)

### O que foi feito

- As vagas do Diário passam a ter prazo e, quando o ato a diz, área científica. No teste com a edição de 22/12, as seis ganharam prazo e três ganharam área.
- O robô baixa uma vez por dia o PDF gratuito da edição (458 páginas) e fica só com o prazo e a área.
- O site marca estas datas com "prazo calculado por nós, confirme no anúncio".

### Conceitos novos

- **Escolher o caminho mais estável:** a página de cada ato usa uma chamada interna, com códigos que mudam a cada versão do site. O PDF da edição tem um endereço público e previsível.
- **`cryptography`:** abre PDF cifrados. O do Diário abre sem senha e autoriza copiar o texto. Se um PDF não autorizar, o robô não o lê. A alternativa seria outro leitor de PDF, mais pesado.
- **Validar e mostrar a incerteza:** a conta bateu com os dois concursos de Coimbra publicados no mesmo dia. No do Porto, o portal dá 05/01 e a conta, 07/01. Quando há portal, vale a data dele. Quando não há, o site avisa que a data é calculada.
- **Falhar sem perder:** se o PDF não estiver disponível, a vaga entra na mesma, sem prazo e com aviso.

### Como eu explicaria numa entrevista

> A fonte oficial não trazia o prazo de forma estruturada. Passei a extraí-lo do texto do ato e a calcular a data em dias úteis. Comparei com três casos em que a data era conhecida: dois bateram, um não. Por isso o valor calculado aparece identificado como tal.

## Etapa 7, parte 24: NOVA IMS e LNEC, e uma correção no Diário (22/12/2026)

### O que foi feito

- Duas fontes novas: NOVA IMS (três concursos de professor) e LNEC (três bolsas). São 63 fontes.
- O ITQB ficou de fora: o site novo publica só o título de cada vaga, sem prazo nem edital.
- Correção da parte 23: as vagas do Diário de 22/12 não receberam o prazo na coleta oficial. O robô visita cada site uma vez por dia e guarda o resultado num arquivo bruto. Como o de 22/12 já existia, ele usou esse arquivo, feito antes da melhoria.
- Corrigi o arquivo bruto. A coleta passa agora ao banco, de novo, os arquivos dos últimos 7 dias. Numa cópia do banco, as vagas ganharam o prazo e a contagem ficou igual.

### Conceitos novos

- **Cache:** guardar um resultado para não o pedir outra vez. Poupa os sites, mas pode servir um dado antigo depois de o código mudar.
- **Operação idempotente:** repetir dá o mesmo resultado que fazer uma vez. Recarregar um arquivo é seguro porque a vaga é atualizada pelo `id`, e não acrescentada outra vez.
- **Reprocessar a partir dos dados brutos:** guardar o bruto separado do banco permite corrigir e carregar de novo, sem editar o banco à mão.
- **API usada pela própria página:** a página do LNEC chega vazia, e o navegador pede a lista em JSON. O robô pede a mesma lista, que o robots.txt permite.

### Como eu explicaria numa entrevista

> Uma melhoria passou em todos os testes e não apareceu em produção, porque a coleta reutilizava o arquivo do dia. Encontrei a causa comparando o banco com o que eu esperava. Corrigi o dado bruto e criei uma recarga idempotente dos últimos sete dias, que não duplica nada.

## Etapa 7, parte 25: JusGov, ICVS e Fundação Champalimaud (22/12/2026)

### O que foi feito

- Três fontes novas: os centros de Direito (JusGov) e de Saúde (ICVS) do Minho, e a Fundação Champalimaud. São 66 fontes.
- No teste com os sites reais, a Champalimaud trouxe quatro bolsas. O JusGov e o ICVS não tinham vagas abertas nesse dia.
- A correção da parte 24 funcionou na coleta oficial: as vagas do Diário já têm prazo no site.

### Conceitos novos

- **Testar com o passado:** quando uma fonte está sem vagas, um resultado de zero não prova que o coletor funciona. Rodei o leitor sobre a página de hoje, fingindo que era novembro, e ele encontrou as vagas que estavam abertas.
- **Dado velho que parece atual:** a lista da Champalimaud ainda mostrava uma vaga de 2023. Estar na lista não prova que está aberta. Só contam as publicadas nos últimos 180 dias.
- **Vaga sem data-limite:** "aberta até ser preenchida" é informação, e não uma falha. O prazo fica vazio, e a vaga sai do site quando sair da lista.
- **POST:** pedido que leva dados no corpo, em vez de só um endereço. A página da Champalimaud usa um para dizer quantas vagas quer. Aqui serve só para ler.

### Como eu explicaria numa entrevista

> Duas das três fontes estavam vazias no dia em que as liguei. Para não confundir "sem vagas" com "coletor avariado", testei a leitura com datas anteriores, em que eu sabia que havia vagas abertas.

## Etapa 7, parte 26: Ipatimup e REM do ISEG (22/12/2026)

### O que foi feito

- Duas fontes novas: Ipatimup e REM, o consórcio de Economia e Matemática do ISEG. São 68 fontes. Nenhuma tinha vagas de investigação abertas nesse dia.
- O REM foi testado com datas passadas e encontrou as vagas que estavam abertas. No Ipatimup só havia um assistente técnico, por isso as vagas de investigação do teste são inventadas.
- O portal da Universidade Europeia estava vazio. Não escrevi o coletor, porque não havia nenhum exemplo para conferir.

### Conceitos novos

- **Dados embutidos na página:** a do Ipatimup parece vazia para um robô, porque é o JavaScript que a desenha. Mas os dados já vêm nela, em JSON. Antes de procurar outro caminho, vale ler o código da página.
- **Regra pela data, e não pelo título da secção:** o REM separa vagas abertas e antigas em blocos. Só vimos o bloco das antigas, então o coletor olha a data de fecho, que existe nos dois.
- **Não programar às cegas:** sem um exemplo real, um coletor pode devolver zero para sempre sem ninguém notar. É melhor deixar a fonte anotada.

### Como eu explicaria numa entrevista

> Escolhi não integrar uma fonte que estava vazia. Sem dados para validar, o risco de um erro silencioso era maior do que o benefício. Ficou registada para nova verificação.

## Etapa 7, parte 27: a área das vagas "a confirmar" (22/12/2026)

### O que foi feito

- Das 247 vagas, 40 estavam sem área. Numa cópia do banco, passaram a 19.
- Em 20 delas, a área estava no anúncio ou no edital em PDF: ISEP (10), Leiria (5), GIMM (2), IGOT (2) e Técnico (1). A outra, do INESC TEC, resolveu-se com a palavra "software" nas regras.
- Geografia Física passou a contar como ciência natural. Geografia, sem mais nada, continua em ciências sociais.
- Se um dia a leitura falhar, o banco mantém a área que já tinha.
- Continuam sem área: Bragança (9), INESC-ID (5) e mais cinco vagas. Bragança não escreve a área na lista, e o INESC-ID liga ao Euraxess, que não podemos coletar.

### Conceitos novos

- **Enriquecimento:** completar um registo com dados de um segundo lugar. A lista dá o prazo, e o anúncio dá a área.
- **Não deduzir:** o edital de Castelo Branco pede um mestrado em Ciências Agrárias, mas não diz a área da bolsa. O curso pedido é uma pista, não a resposta, e a vaga fica "a confirmar".
- **Atualizar sem perder:** no SQL, `CASE` escolhe entre o valor novo e o antigo. Sem ele, uma falha de rede apagaria uma área já conhecida.
- **Letras coladas:** alguns PDF guardam "fi" como um só caractere. "cientíﬁca" e "científica" parecem iguais, mas são textos diferentes para o computador.

### Como eu explicaria numa entrevista

> Reduzi para metade os registos sem classificação, com uma segunda leitura nos documentos de origem. Comparei a base antes e depois, registo a registo, para garantir que a mudança só afetava os casos em falta.

## Etapa 7, parte 28: o grau mínimo exigido (22/12/2026)

### O que foi feito

- Só 5 das 247 vagas diziam o grau. Numa cópia do banco, passaram a 112: 29 pedem licenciatura, 26 mestrado e 57 doutoramento.
- O título resolveu 75, além das 5 que já o tinham. As outras 32 vieram dos anúncios do INESC TEC, da UTAD, de Leiria e do LNEC.
- O site ganhou o filtro "Grau mínimo".
- As 135 que faltam estão sobretudo em Coimbra (39) e no Porto (32), onde não abrimos a página de detalhe porque traz nomes do júri.

### Conceitos novos

- **Definir antes de contar:** "grau exigido" podia querer dizer o grau que a pessoa tem, ou o que está a tirar. Escolhemos o mínimo que já tem de ter.
- **Regra na classificação, e não na coleta:** o que se descobre no título é calculado de novo todos os dias. Assim vale também para as vagas antigas, e o dado original fica como veio.
- **Cuidado com a primeira ocorrência:** um edital dizia "Mestres... ou Licenciados". Ler só o primeiro grau daria uma resposta errada, por isso o código junta todos e fica com o mais baixo.

### Como eu explicaria numa entrevista

> Um campo existia no esquema, mas estava quase vazio. Defini o conceito, enriqueci-o a partir do título, da lei e dos documentos, e deixei como desconhecido o que nenhum deles dizia.

## Etapa 8, parte 3: o grau na página Números (23/12/2026)

### O que foi feito

- Uma consulta nova, `consultas/graus.sql`, e um gráfico: que vínculo se oferece a quem tem cada grau.
- A regra do doutoramento foi conferida nos diplomas: artigos 40.º a 41.º-A do Estatuto da Carreira Docente Universitária e artigo 10.º do Estatuto da Carreira de Investigação (Lei 55/2025). A leitura trouxe uma correção: o professor coordenador principal também exige doutoramento.
- A coleta de 23/12 foi a primeira de um dia novo com as 68 fontes. Levou 17 minutos, e sete fontes falharam no GitHub, embora respondam ao meu computador. O limite de tempo passou de 30 para 60 minutos.

### Conceitos novos

- **Conferir a regra na fonte:** uma regra escrita de memória pode estar quase certa. Ler a lei custou pouco e corrigiu um caso.
- **Dado em falta não é ao acaso:** nos professores e em quase todos os contratos, o grau vem da lei. Nas bolsas, depende de o anúncio o dizer. Por isso o gráfico não serve para dizer que há mais vagas para doutorados do que para licenciados.
- **Bloqueio por origem:** alguns sites desconfiam dos endereços de centros de dados, como os do GitHub, e não dos de uma casa.

### Como eu explicaria numa entrevista

> Publiquei o indicador com a sua limitação escrita ao lado: o grau era conhecido em proporções muito diferentes conforme o vínculo, e comparar totais entre graus levaria a uma conclusão errada.

## Etapa 8, parte 4: a saúde da coleta (23/12/2026)

### O que foi feito

- A coleta passou a visitar até oito fontes ao mesmo tempo. No teste, no meu computador, as 68 somaram 945 segundos de visitas em 214 segundos de relógio. As contagens foram iguais às da coleta oficial do dia, nas 61 fontes que ela leu.
- Uma regra comum, o `Rodizio`, garante os 2 segundos entre pedidos ao mesmo site, mesmo que dois coletores o visitem.
- A página Fontes diz quantas fontes não foram lidas na última coleta e desde quando.
- O registro mostra quantos segundos cada fonte demorou.

### Conceitos novos

- **Linhas de execução (threads):** o programa passa quase todo o tempo à espera de respostas. Enquanto espera por um site, pode falar com outro.
- **Um só a escrever:** as visitas são paralelas, mas a gravação é uma de cada vez, porque o SQLite só aceita um a escrever.
- **Tranca (lock):** dois coletores não podem marcar a mesma hora para o mesmo site. A tranca faz com que marquem um de cada vez.
- **Observabilidade:** mostrar o que falhou, onde e desde quando, em vez de deixar o leitor pensar que não há vagas.

### Como eu explicaria numa entrevista

> A coleta crescia com o número de fontes e chegou a 17 minutos. Pus as visitas em paralelo, mantive a pausa por site e deixei a escrita no banco sequencial. O teste em paralelo levou menos de 4 minutos, com as mesmas contagens.

## Etapa 8, parte 5: a categoria "estudante" (23/12/2026)

### O que foi feito

- As bolsas de iniciação, de doutoramento e para estudantes deixaram de aparecer como "não informado". São 20 das 262 vagas reunidas, e 18 das 247 abertas nesse dia.
- A categoria aparece no filtro, em cada vaga ("para estudantes") e no gráfico por grau.

### Conceitos novos

- **Desconhecido é diferente de outra coisa:** estas vagas diziam a quem se destinam. Guardá-las em "não informado" escondia uma informação que tínhamos.
- **A ordem das regras decide os empates:** "estudante" é a última regra. Em "estudante licenciado", vale licenciatura, porque é mais precisa.
- **Reclassificar sem coletar de novo:** o título original está no banco, por isso uma regra nova vale também para as vagas antigas.

### Como eu explicaria numa entrevista

> Separei o dado bruto da classificação. Quando criei uma categoria, bastou acrescentar uma regra, e todo o histórico foi reclassificado. Comparei antes e depois, vaga a vaga, para confirmar que só mudaram as esperadas.

## Etapa 8, parte 6: o que conta como vaga (23/12/2026)

### O que foi feito

- Promoções internas e bolsas que só pagam a propina deixam de entrar, em todas as fontes. Nesse dia não havia nenhuma no banco: a regra é preventiva.
- Ficou confirmado que Geografia Física é ciência natural e que o CES e o ICS ficam em Ciências sociais quando a vaga não diz a área.

### Conceitos novos

- **Definir a população:** antes de contar, é preciso dizer o que se conta. Uma promoção interna parece uma vaga, mas não abre um lugar a quem está de fora.
- **Regra num lugar só:** a exclusão está na limpeza, e não em cada coletor, por isso vale também para as fontes futuras.
- **Falsos positivos:** "interna" também aparece em "Medicina Interna". Por isso a regra exige a palavra "concurso" ao lado, ou "interno de promoção", e há um teste para esse caso.

### Como eu explicaria numa entrevista

> Defini os critérios de inclusão antes de acumular histórico, para que os números do início e do fim do período contassem a mesma coisa.

## Etapa 6, parte 2: a lista em páginas (23/12/2026)

### O que foi feito

- A lista mostrava as 247 vagas de uma vez, cerca de 33 telas no computador. Agora mostra 20 por página, em 13 páginas.
- O filtro de prazo ganhou intervalos (até 7, 8 a 14, 15 a 30 e mais de 30 dias). Os filtros cabem numa linha no computador e ficam atrás de um botão no celular.
- As frases curtas e os títulos das vagas passam a usar a largura toda. O limite de largura ficou só nos parágrafos longos, onde ajuda a leitura.
- Cada área tem uma etiqueta com a sua cor (saúde a verde, humanidades a roxo). O nome vem sempre escrito, para ninguém depender só da cor, e o contraste do texto passa do mínimo recomendado (4,5) em todas.

### Conceitos novos

- **Paginação no navegador:** todas as vagas continuam a chegar num só arquivo. O que muda é quantas são desenhadas, por isso o site continua sem servidor.
- **Estado no endereço:** a página e os filtros ficam no endereço (`?pagina=3`). Assim dá para enviar a pesquisa a alguém, e o botão "voltar" funciona.
- **Filtrar volta à página 1:** quem está na página 9 e filtra para 16 vagas ficaria numa página que já não existe.

### Como eu explicaria numa entrevista

> A lista cresceu até ficar difícil de percorrer. Paginei no navegador, guardei o estado no endereço e percorri as 13 páginas para confirmar que o total batia com o arquivo de dados.
