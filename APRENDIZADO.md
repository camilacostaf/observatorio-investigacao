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
