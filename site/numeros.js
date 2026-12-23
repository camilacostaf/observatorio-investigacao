import { criar, formatarData, numero, plural } from "./comum.js";

// A cor acompanha o vínculo em todos os gráficos, sempre nesta ordem.
const VINCULOS = ["bolsa", "contrato", "docência", "outro"];
const ORDEM_DOS_TIPOS = [
  "Universidades públicas", "Politécnicos", "Centros e laboratórios", "Privadas e fundações", "Outras"];
const ORDEM_DOS_GRAUS = ["Estudante", "Licenciatura", "Mestrado", "Doutoramento", "Não informado"];
const MINIMO_PARA_MEDIANA = 5; // com menos vagas, a mediana muda com uma só

const pegar = (id) => document.querySelector(`#${id}`);
const maiuscula = (texto) => texto[0].toUpperCase() + texto.slice(1);
const soma = (numeros) => numeros.reduce((total, n) => total + n, 0);
const percentagem = (parte, total) => `${Math.round((100 * parte) / total)}%`;

// "a confirmar" e outros casos raros ficam juntos em "outro".
const nomeDoVinculo = (vinculo) => (VINCULOS.includes(vinculo) ? vinculo : "outro");

// [{grupo, vinculo, vagas}] vira [{nome, valores: {bolsa: 58, ...}, total}]
function agrupar(linhas) {
  const grupos = new Map();
  for (const { grupo = "Todas", vinculo, vagas } of linhas) {
    if (!grupos.has(grupo)) grupos.set(grupo, Object.fromEntries(VINCULOS.map((v) => [v, 0])));
    grupos.get(grupo)[nomeDoVinculo(vinculo)] += vagas;
  }
  return [...grupos].map(([nome, valores]) => ({
    nome: maiuscula(nome), valores, total: soma(Object.values(valores)),
  }));
}

const comVagas = (grupos) => VINCULOS.filter((v) => grupos.some((g) => g.valores[v]));

function criarLegenda(vinculos) {
  const legenda = criar("ul", "", "legenda");
  legenda.append(...vinculos.map((v) => {
    const item = criar("li", maiuscula(v));
    item.dataset.vinculo = v;
    return item;
  }));
  return legenda;
}

// Os gráficos mostram a forma; a tabela tem todos os números, também para leitores de tela.
function criarTabela(titulo, colunas, linhas) {
  const detalhes = criar("details");
  detalhes.append(criar("summary", "Ver os números em tabela"));
  const tabela = criar("table");
  tabela.append(criar("caption", titulo));
  const cabecalho = criar("tr");
  cabecalho.append(...colunas.map((coluna, i) => {
    const celula = criar("th", coluna, i ? "numero" : "");
    celula.scope = "col";
    return celula;
  }));
  const topo = criar("thead");
  topo.append(cabecalho);
  const corpo = criar("tbody");
  corpo.append(...linhas.map(([nome, ...valores]) => {
    const linha = criar("tr");
    const celula = criar("th", nome);
    celula.scope = "row";
    linha.append(celula, ...valores.map((valor) => criar("td", String(valor), "numero")));
    return linha;
  }));
  tabela.append(topo, corpo);
  const rolar = criar("div", "", "rolar");
  rolar.append(tabela);
  detalhes.append(rolar);
  return detalhes;
}

const dica = criar("div", "", "dica");
dica.hidden = true;
document.body.append(dica);

// A dica aparece com o rato ou com o teclado e só repete o que a tabela já diz.
function ligarDica(elemento, titulo, linhas) {
  const mostrar = (x, y) => {
    dica.replaceChildren(criar("strong", titulo), ...linhas.map(({ valor, nome, vinculo }) => {
      const linha = criar("div");
      if (vinculo) linha.dataset.vinculo = vinculo;
      linha.append(criar("b", valor), ` ${nome}`);
      return linha;
    }));
    dica.hidden = false;
    const largura = dica.offsetWidth;
    dica.style.left = `${Math.max(8, Math.min(x + 12, innerWidth - largura - 8))}px`;
    const abaixo = y + 16 + dica.offsetHeight < innerHeight;
    dica.style.top = `${abaixo ? y + 16 : y - dica.offsetHeight - 12}px`;
  };
  const esconder = () => { dica.hidden = true; };
  elemento.tabIndex = 0;
  elemento.setAttribute("role", "img");
  elemento.setAttribute("aria-label",
    `${titulo}: ${linhas.map((l) => `${l.valor} ${l.nome}`).join(", ")}`);
  elemento.addEventListener("pointermove", (e) => mostrar(e.clientX, e.clientY));
  elemento.addEventListener("pointerleave", esconder);
  elemento.addEventListener("focus", () => {
    const lugar = elemento.getBoundingClientRect();
    mostrar(lugar.left, lugar.bottom - 12);
  });
  elemento.addEventListener("blur", esconder);
}

const partesDaDica = (grupo) => VINCULOS.filter((v) => grupo.valores[v]).map((v) => ({
  valor: numero.format(grupo.valores[v]), vinculo: v,
  nome: `${v} (${percentagem(grupo.valores[v], grupo.total)})`,
}));

function desenharBarras(destino, titulo, colunaNome, grupos) {
  const maior = Math.max(...grupos.map((g) => g.total));
  const barras = criar("div", "", "barras");
  barras.append(...grupos.map((grupo) => {
    const linha = criar("div", "", "linha");
    const trilho = criar("div", "", "trilho");
    const barra = criar("div", "", "barra");
    barra.style.width = `${(100 * grupo.total) / maior}%`;
    barra.append(...VINCULOS.filter((v) => grupo.valores[v]).map((v) => {
      const parte = criar("span");
      parte.dataset.vinculo = v;
      parte.style.flexGrow = grupo.valores[v];
      return parte;
    }));
    trilho.append(barra, criar("span", numero.format(grupo.total), "valor"));
    linha.append(criar("span", grupo.nome, "rotulo"), trilho);
    ligarDica(linha, grupo.nome, partesDaDica(grupo));
    return linha;
  }));
  const vinculos = comVagas(grupos);
  destino.replaceChildren(criarLegenda(vinculos), barras, criarTabela(
    titulo, [colunaNome, ...vinculos.map(maiuscula), "Total"],
    grupos.map((g) => [g.nome, ...vinculos.map((v) => g.valores[v]), g.total])));
}

function desenharVinculos(destino, grupo) {
  const barra = criar("div", "", "inteira");
  barra.append(...VINCULOS.filter((v) => grupo.valores[v]).map((v) => {
    const parte = criar("span");
    parte.dataset.vinculo = v;
    parte.style.flexGrow = grupo.valores[v];
    // Num bloco estreito o texto não cabe: o valor fica na dica e na tabela.
    if (grupo.valores[v] / grupo.total > 0.07) parte.textContent = percentagem(grupo.valores[v], grupo.total);
    return parte;
  }));
  ligarDica(barra, "Todas as vagas", partesDaDica(grupo));
  const vinculos = comVagas([grupo]);
  destino.replaceChildren(criarLegenda(vinculos), barra, criarTabela(
    "Vagas por vínculo", ["Vínculo", "Vagas", "Parte do total"],
    // com uma casa decimal, para a soma dar 100%
    vinculos.map((v) => [maiuscula(v), grupo.valores[v],
      `${numero.format((100 * grupo.valores[v]) / grupo.total)}%`])));
}

function desenharDias(destino, linhas) {
  const suficientes = linhas.filter((l) => l.vagas >= MINIMO_PARA_MEDIANA);
  const maior = Math.max(...suficientes.map((l) => l.mediana));
  const barras = criar("div", "", "barras");
  barras.append(...suficientes.map((l) => {
    const linha = criar("div", "", "linha");
    const trilho = criar("div", "", "trilho");
    const barra = criar("div", "", "barra");
    barra.style.width = `${(100 * l.mediana) / maior}%`;
    const parte = criar("span");
    parte.dataset.vinculo = nomeDoVinculo(l.vinculo);
    barra.append(parte);
    trilho.append(barra, criar("span", plural(l.mediana, "dia", "dias"), "valor"));
    linha.append(criar("span", maiuscula(l.vinculo), "rotulo"), trilho);
    ligarDica(linha, maiuscula(l.vinculo), [
      { valor: numero.format(l.mediana), nome: "dias, mediana" },
      { valor: `${l.minimo} a ${l.maximo}`, nome: "dias, do menor ao maior" },
      { valor: numero.format(l.vagas), nome: "vagas com as duas datas" }]);
    return linha;
  }));
  destino.replaceChildren(barras, criarTabela(
    "Dias entre a abertura e o prazo", ["Vínculo", "Mediana", "Mínimo", "Máximo", "Vagas com as duas datas"],
    linhas.map((l) => [maiuscula(l.vinculo), numero.format(l.mediana), l.minimo, l.maximo, l.vagas])));
}

function mostrar(dados, trimestre) {
  const [todas] = agrupar(trimestre.vinculos);
  const { cobertura } = trimestre;
  const desde = trimestre.inicio > dados.primeira_coleta ? trimestre.inicio : dados.primeira_coleta;
  const ate = trimestre.fim < dados.ultima_coleta ? trimestre.fim : dados.ultima_coleta;
  const quando = desde === ate ? `em ${formatarData(desde)}`
    : `entre ${formatarData(desde)} e ${formatarData(ate)}`;
  pegar("resumo").textContent =
    `De ${plural(todas.total, "vaga reunida", "vagas reunidas")} ${quando}, ` +
    `${numero.format(todas.valores.bolsa)} são bolsas (${percentagem(todas.valores.bolsa, todas.total)}) ` +
    `e ${numero.format(todas.valores.contrato)} são contratos de investigação ` +
    `(${percentagem(todas.valores.contrato, todas.total)}).`;

  desenharVinculos(pegar("vinculos"), todas);

  const semArea = (g) => g.nome === "A confirmar";
  const areas = agrupar(trimestre.areas).sort((a, b) => semArea(a) - semArea(b) || b.total - a.total);
  desenharBarras(pegar("areas"), "Vagas por área e vínculo", "Área", areas);
  const [lider] = areas.filter((g) => !semArea(g)).sort((a, b) => b.valores.contrato - a.valores.contrato);
  pegar("frase-areas").textContent = lider?.valores.contrato
    ? `${lider.nome} aceita ${lider.valores.contrato} dos ${todas.valores.contrato} contratos.` : "";

  mostrarGraus(agrupar(trimestre.graus), todas.total);

  const tipos = agrupar(trimestre.instituicoes)
    .sort((a, b) => ORDEM_DOS_TIPOS.indexOf(a.nome) - ORDEM_DOS_TIPOS.indexOf(b.nome));
  desenharBarras(pegar("instituicoes"), "Vagas por tipo de instituição e vínculo", "Tipo", tipos);

  desenharDias(pegar("dias"), trimestre.dias);
  pegar("nota-dias").textContent =
    `${plural(cobertura.sem_duracao, "vaga ficou", "vagas ficaram")} de fora, por faltar a data de abertura ou o prazo no anúncio.`;

  const forte = criar("strong", "O acompanhamento é recente.");
  pegar("cobertura").replaceChildren(forte,
    ` A recolha começou em ${formatarData(dados.primeira_coleta)}. Neste período houve ${cobertura.fontes} fontes. ` +
    (dados.trimestres.some((t) => t.comparacao) ? "" :
      "A primeira comparação possível é entre o 1.º e o 2.º trimestre de 2027, em julho. ") +
    "Só comparamos fontes acompanhadas nos dois trimestres, porque fonte nova não é aumento de vagas.");

  pegar("vies").hidden = !cobertura.ja_abertas;
  pegar("ja-abertas").textContent = `${numero.format(cobertura.ja_abertas)} das ${plural(cobertura.vagas, "vaga", "vagas")}`;
  mostrarEvolucao(trimestre);
}

function mostrarGraus(graus, total) {
  graus.sort((a, b) => ORDEM_DOS_GRAUS.indexOf(a.nome) - ORDEM_DOS_GRAUS.indexOf(b.nome));
  desenharBarras(pegar("graus"), "Vagas por grau mínimo e vínculo", "Grau mínimo", graus);
  const doutores = graus.find((g) => g.nome === "Doutoramento");
  pegar("frase-graus").textContent = doutores
    ? `Entre as ${plural(doutores.total, "vaga identificada", "vagas identificadas")} para quem já tem doutoramento, ` +
      `${numero.format(doutores.valores.bolsa)} são bolsas e ${numero.format(doutores.valores.contrato)} são contratos de investigação.` : "";
  const semGrau = graus.find((g) => g.nome === "Não informado")?.total ?? 0;
  pegar("nota-graus").textContent =
    `Só sabemos o que é exigido em ${numero.format(total - semGrau)} das ${plural(total, "vaga", "vagas")}. ` +
    "“Estudante” junta as bolsas de iniciação e as de quem está a tirar um curso, quando o título não diz o grau já concluído. " +
    "Nos professores universitários e na maioria dos contratos, o doutoramento vem da lei. Nas bolsas, só contamos o que o anúncio diz, " +
    "e muitas ficam em \"não informado\". Por isso, não compare o tamanho das barras entre graus.";
}

function mostrarEvolucao({ nome, comparacao }) {
  pegar("evolucao").hidden = !comparacao;
  if (!comparacao) return;
  const grupos = agrupar(comparacao.vinculos.flatMap(({ vinculo, antes, depois }) => [
    { grupo: comparacao.anterior, vinculo, vagas: antes }, { grupo: nome, vinculo, vagas: depois }]));
  const [antes, depois] = grupos;
  desenharBarras(pegar("comparacao"), "Vagas novas por trimestre e vínculo", "Trimestre", grupos);
  pegar("frase-evolucao").textContent =
    `${plural(depois.total, "vaga nova", "vagas novas")}, contra ${numero.format(antes.total)} no trimestre anterior.`;
  pegar("nota-evolucao").textContent =
    `Conta só ${plural(comparacao.fontes, "fonte acompanhada", "fontes acompanhadas")} durante os dois trimestres ` +
    "e só vagas surgidas nesse período. Por isso o total pode ser menor do que o dos outros gráficos.";
}

try {
  const resposta = await fetch("numeros.json", { cache: "no-cache" });
  if (!resposta.ok) throw new Error(`numeros.json: ${resposta.status}`);
  const dados = await resposta.json();
  if (dados.trimestres.length > 1) {
    const periodo = pegar("periodo");
    const escolha = periodo.querySelector("select");
    escolha.append(...dados.trimestres.map((t, i) => new Option(t.nome, i)));
    escolha.addEventListener("change", () => mostrar(dados, dados.trimestres[escolha.value]));
    periodo.hidden = false;
  }
  mostrar(dados, dados.trimestres[0]);
  pegar("graficos").hidden = false;
} catch (erro) {
  console.error(erro);
  pegar("resumo").textContent = "Não foi possível carregar os números. Tente recarregar a página.";
}
