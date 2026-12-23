import { carregarDados, criar, diasEntre, formatarData, hojeEmLisboa } from "./comum.js";

const formulario = document.querySelector("#filtros");
const lista = document.querySelector("#lista");
const paginacao = document.querySelector("#paginacao");
const botaoFiltros = document.querySelector("#abrir-filtros");
const hoje = hojeEmLisboa();
const POR_PAGINA = 20;
// Dias que faltam: do primeiro ao último, inclusive.
const INTERVALOS = { "7": [0, 7], "8-14": [8, 14], "15-30": [15, 30], "31+": [31, Infinity] };
// O formato curto do navegador em português é "22/12"; "22 dez" lê-se mais depressa.
const MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const diaEMes = (data) => `${Number(data.slice(8))} ${MESES[Number(data.slice(5, 7)) - 1]}`;
const maiuscula = (texto) => texto.charAt(0).toUpperCase() + texto.slice(1);

// "Eletrotécnica" e "eletrotecnica" devem dar o mesmo resultado na busca.
const simplificar = (texto) =>
  texto.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();

function preencherOpcoes(nome, valores) {
  const contagem = new Map();
  for (const valor of valores) contagem.set(valor, (contagem.get(valor) ?? 0) + 1);
  // "a confirmar" fica no fim, por não ser uma escolha de verdade.
  const ordem = [...contagem.keys()].sort((a, b) =>
    (a === "a confirmar") - (b === "a confirmar") || a.localeCompare(b, "pt"));
  for (const valor of ordem) {
    const opcao = criar("option", `${maiuscula(valor)} (${contagem.get(valor)})`);
    opcao.value = valor;
    formulario.elements[nome].append(opcao);
  }
}

// Do grau mais baixo para o mais alto, e não por ordem alfabética.
function preencherGraus(vagas) {
  const graus = { estudante: "Estudante", licenciatura: "Licenciatura", mestrado: "Mestrado", doutoramento: "Doutoramento", desconhecido: "Não informado" };
  for (const [valor, nome] of Object.entries(graus)) {
    const quantas = vagas.filter((vaga) => vaga.grau === valor).length;
    if (!quantas) continue;
    const opcao = criar("option", `${nome} (${quantas})`);
    opcao.value = valor;
    formulario.elements.grau.append(opcao);
  }
}

function combinaPrazo(vaga, escolha) {
  if (!escolha) return true;
  if (escolha === "sem") return !vaga.prazo;
  if (!vaga.prazo) return false;
  const faltam = diasEntre(hoje, vaga.prazo);
  const [primeiro, ultimo] = INTERVALOS[escolha];
  return faltam >= primeiro && faltam <= ultimo;
}

function filtrar(vagas, filtros) {
  const palavras = simplificar(filtros.q).split(/\s+/).filter(Boolean);
  return vagas.filter((vaga) =>
    palavras.every((palavra) => vaga.busca.includes(palavra))
    && (!filtros.area || vaga.areas.includes(filtros.area))
    && (!filtros.vinculo || vaga.vinculo === filtros.vinculo)
    && (!filtros.grau || vaga.grau === filtros.grau)
    && (!filtros.instituicao || vaga.instituicao === filtros.instituicao)
    && combinaPrazo(vaga, filtros.prazo));
}

function desenharVaga(vaga) {
  const item = criar("li", "", "vaga");
  item.append(criar("p", maiuscula(vaga.vinculo), "vinculo"));

  const corpo = criar("div");
  const titulo = criar("h3");
  const link = criar("a", vaga.titulo);
  link.href = vaga.link;
  titulo.append(link);
  corpo.append(titulo);

  const local = [vaga.unidade, vaga.instituicao].filter(Boolean).join(", ");
  corpo.append(criar("p", [vaga.categoria, local].filter(Boolean).join(" · "), "local"));

  const areas = criar("ul", "", "areas");
  for (const area of vaga.areas) {
    const etiqueta = criar("li", area === "a confirmar" ? "Área a confirmar" : area);
    etiqueta.dataset.area = area; // a cor de cada área está no estilo.css
    areas.append(etiqueta);
  }
  corpo.append(areas);

  const notas = [];
  if (vaga.grau === "estudante") notas.push("para estudantes");
  else if (vaga.grau !== "desconhecido") notas.push(`grau mínimo: ${vaga.grau}`);
  if (vaga.abertura > hoje) notas.push(`candidaturas a partir de ${formatarData(vaga.abertura, { day: "numeric", month: "long" })}`);
  if (vaga.calculado) notas.push("prazo calculado por nós, confirme no anúncio");
  if (!vaga.prazo && vaga.abertura) notas.push(`publicada em ${formatarData(vaga.abertura, { day: "numeric", month: "long" })}`);
  if (vaga.referencia) notas.push(`ref. ${vaga.referencia}`);
  if (notas.length) corpo.append(criar("p", maiuscula(notas.join(" · ")), "notas"));

  item.append(corpo);
  return item;
}

function desenharDia(prazo, vagas) {
  const secao = criar("section", "", "dia");
  const titulo = criar("h2");
  if (prazo) {
    const faltam = diasEntre(hoje, prazo);
    const data = criar("time", diaEMes(prazo));
    data.dateTime = prazo;
    const falta = faltam === 0 ? "termina hoje" : faltam === 1 ? "termina amanhã" : `faltam ${faltam} dias`;
    titulo.append(data, " ", criar("span", falta, faltam <= 3 ? "falta urgente" : "falta"));
  } else {
    titulo.append(criar("span", "Prazo não informado", "sem-prazo"), " ", criar("span", "ver no anúncio", "falta"));
  }
  const itens = criar("ul");
  itens.append(...vagas.map(desenharVaga));
  secao.append(titulo, itens);
  return secao;
}

// O endereço guarda os filtros e a página, para se poder voltar atrás ou enviar a pesquisa.
function montarEndereco(filtros, pagina) {
  const partes = new URLSearchParams(Object.entries(filtros).filter(([, valor]) => valor));
  if (pagina > 1) partes.set("pagina", pagina);
  return partes.size ? `?${partes}` : location.pathname;
}

// Primeira, última e três seguidas à volta da atual; null marca um salto: 1 … 5 6 7 … 13
function escolherPaginas(atual, total) {
  const centro = Math.min(Math.max(atual, 2), total - 1);
  const numeros = [...Array(total).keys()].map((n) => n + 1)
    .filter((n) => n === 1 || n === total || Math.abs(n - centro) <= 1);
  return numeros.flatMap((n, i) => {
    const salto = i ? n - numeros[i - 1] : 1;
    if (salto === 2) return [n - 1, n]; // reticências no lugar de um só número não poupam nada
    return salto > 2 ? [null, n] : [n];
  });
}

function desenharPaginacao(filtros, atual, total) {
  const ligar = (texto, pagina, classe = "") => {
    // São ligações de verdade: dá para abrir noutro separador ou copiar o endereço.
    const link = criar("a", texto, classe);
    link.href = montarEndereco(filtros, pagina);
    link.dataset.pagina = pagina;
    return link;
  };
  const numeros = criar("ol");
  for (const n of escolherPaginas(atual, total)) {
    const item = criar("li");
    if (n === null) {
      item.append(criar("span", "…"));
    } else {
      const link = ligar(String(n), n);
      link.setAttribute("aria-label", `Página ${n}`);
      if (n === atual) link.setAttribute("aria-current", "page");
      item.append(link);
    }
    numeros.append(item);
  }
  paginacao.hidden = total <= 1;
  paginacao.replaceChildren(
    atual > 1 ? ligar("Anterior", atual - 1, "anterior") : criar("span", "", "anterior"),
    numeros,
    atual < total ? ligar("Seguinte", atual + 1, "seguinte") : criar("span", "", "seguinte"));
}

function lerEndereco() {
  const partes = new URLSearchParams(location.search);
  formulario.reset();
  for (const [nome, valor] of partes) {
    const campo = formulario.elements[nome];
    if (!campo) continue;
    campo.value = valor;
    if (campo.selectedIndex === -1) campo.selectedIndex = 0; // opção que já não existe
  }
  return Number.parseInt(partes.get("pagina"), 10) || 1;
}

function desenhar(vagas, pedida = 1) {
  const filtros = Object.fromEntries(new FormData(formulario));
  const visiveis = filtrar(vagas, filtros);
  const comFiltro = Object.values(filtros).some(Boolean);
  const total = Math.max(1, Math.ceil(visiveis.length / POR_PAGINA));
  const pagina = Math.min(Math.max(1, pedida), total);
  const inicio = (pagina - 1) * POR_PAGINA;
  const daPagina = visiveis.slice(inicio, inicio + POR_PAGINA);

  document.querySelector("#contagem").textContent = visiveis.length === 1 ? "1 vaga"
    : total === 1 ? `${visiveis.length} vagas, por ordem de prazo`
    : `Vagas ${inicio + 1} a ${inicio + daPagina.length} de ${visiveis.length}, por ordem de prazo`;
  document.querySelector("#limpar").hidden = !comFiltro;
  const ativos = Object.entries(filtros).filter(([nome, valor]) => nome !== "q" && valor).length;
  botaoFiltros.textContent = ativos ? `Filtros (${ativos})` : "Filtros";

  const porDia = Map.groupBy
    ? Map.groupBy(daPagina, (vaga) => vaga.prazo)
    : daPagina.reduce((dias, vaga) => dias.set(vaga.prazo, [...(dias.get(vaga.prazo) ?? []), vaga]), new Map());
  lista.replaceChildren(...[...porDia].map(([prazo, doDia]) => desenharDia(prazo, doDia)));
  if (!visiveis.length) {
    lista.append(criar("p", "Nenhuma vaga aberta com estes filtros. Experimente tirar um deles.", "vazio"));
  }
  desenharPaginacao(filtros, pagina, total);
  return montarEndereco(filtros, pagina);
}

try {
  const dados = await carregarDados();
  // O arquivo pode ter horas: o que venceu entretanto sai da lista aqui.
  const vagas = dados.vagas.filter((vaga) => !vaga.prazo || vaga.prazo >= hoje);
  for (const vaga of vagas) {
    vaga.busca = simplificar([vaga.titulo, vaga.categoria, vaga.referencia, vaga.unidade,
      vaga.instituicao, vaga.vinculo, ...vaga.areas].join(" "));
  }
  document.querySelector("#resumo").replaceChildren(
    criar("span", `${vagas.length} bolsas, contratos e lugares de docência com candidaturas abertas.`), " ",
    criar("span", `Consultamos ${dados.fontes.length} fontes oficiais todos os dias; a última verificação foi em ${formatarData(dados.verificado_em)}.`));

  preencherOpcoes("area", vagas.flatMap((vaga) => vaga.areas));
  preencherOpcoes("vinculo", vagas.map((vaga) => vaga.vinculo));
  preencherGraus(vagas);
  preencherOpcoes("instituicao", vagas.map((vaga) => vaga.instituicao).filter(Boolean));

  // Filtrar volta sempre à primeira página e não enche o histórico do navegador.
  const refazer = (pagina) => history.replaceState(null, "", desenhar(vagas, pagina));
  formulario.addEventListener("input", () => refazer(1));
  formulario.addEventListener("submit", (evento) => evento.preventDefault());
  document.querySelector("#limpar").addEventListener("click", () => {
    formulario.reset();
    refazer(1);
    formulario.elements.q.focus();
  });
  // Mudar de página entra no histórico: o botão "voltar" regressa à página anterior.
  paginacao.addEventListener("click", (evento) => {
    const link = evento.target.closest("a");
    if (!link || evento.ctrlKey || evento.metaKey || evento.shiftKey) return;
    evento.preventDefault();
    history.pushState(null, "", desenhar(vagas, Number(link.dataset.pagina)));
    document.querySelector(".contagem").scrollIntoView();
    lista.focus({ preventScroll: true });
  });
  addEventListener("popstate", () => desenhar(vagas, lerEndereco()));
  botaoFiltros.addEventListener("click", () => {
    const aberto = formulario.classList.toggle("aberto");
    botaoFiltros.setAttribute("aria-expanded", aberto);
  });
  refazer(lerEndereco());
} catch (erro) {
  console.error(erro);
  document.querySelector("#resumo").textContent =
    "Não foi possível carregar as vagas. Tente recarregar a página.";
}
