import { carregarDados, criar, diasEntre, formatarData, hojeEmLisboa } from "./comum.js";

const formulario = document.querySelector("#filtros");
const lista = document.querySelector("#lista");
const hoje = hojeEmLisboa();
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
  return escolha === "7" ? faltam <= 7 : faltam > 7;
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

  const notas = [vaga.areas.map((a) => a === "a confirmar" ? "Área a confirmar" : a).join(", ")];
  if (vaga.grau === "estudante") notas.push("para estudantes");
  else if (vaga.grau !== "desconhecido") notas.push(`grau mínimo: ${vaga.grau}`);
  if (vaga.abertura > hoje) notas.push(`candidaturas a partir de ${formatarData(vaga.abertura, { day: "numeric", month: "long" })}`);
  if (vaga.calculado) notas.push("prazo calculado por nós, confirme no anúncio");
  if (!vaga.prazo && vaga.abertura) notas.push(`publicada em ${formatarData(vaga.abertura, { day: "numeric", month: "long" })}`);
  if (vaga.referencia) notas.push(`ref. ${vaga.referencia}`);
  corpo.append(criar("p", notas.join(" · "), "notas"));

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

function desenhar(vagas) {
  const filtros = Object.fromEntries(new FormData(formulario));
  const visiveis = filtrar(vagas, filtros);
  const comFiltro = Object.values(filtros).some(Boolean);

  document.querySelector("#contagem").textContent = visiveis.length === 1
    ? "1 vaga, por ordem de prazo" : `${visiveis.length} vagas, por ordem de prazo`;
  document.querySelector("#limpar").hidden = !comFiltro;

  const porDia = Map.groupBy
    ? Map.groupBy(visiveis, (vaga) => vaga.prazo)
    : visiveis.reduce((dias, vaga) => dias.set(vaga.prazo, [...(dias.get(vaga.prazo) ?? []), vaga]), new Map());
  lista.replaceChildren(...[...porDia].map(([prazo, doDia]) => desenharDia(prazo, doDia)));
  if (!visiveis.length) {
    lista.append(criar("p", "Nenhuma vaga aberta com estes filtros. Experimente tirar um deles.", "vazio"));
  }

  // Os filtros ficam no endereço, para se poder guardar ou enviar a pesquisa.
  const endereco = new URLSearchParams(Object.entries(filtros).filter(([, valor]) => valor));
  history.replaceState(null, "", endereco.size ? `?${endereco}` : location.pathname);
}

try {
  const dados = await carregarDados();
  // O arquivo pode ter horas: o que venceu entretanto sai da lista aqui.
  const vagas = dados.vagas.filter((vaga) => !vaga.prazo || vaga.prazo >= hoje);
  for (const vaga of vagas) {
    vaga.busca = simplificar([vaga.titulo, vaga.categoria, vaga.referencia, vaga.unidade,
      vaga.instituicao, vaga.vinculo, ...vaga.areas].join(" "));
  }
  document.querySelector("#resumo").textContent =
    `${vagas.length} bolsas, contratos e lugares de docência com candidaturas abertas. `
    + `Consultamos ${dados.fontes.length} fontes oficiais todos os dias; a última verificação foi em ${formatarData(dados.verificado_em)}.`;

  preencherOpcoes("area", vagas.flatMap((vaga) => vaga.areas));
  preencherOpcoes("vinculo", vagas.map((vaga) => vaga.vinculo));
  preencherGraus(vagas);
  preencherOpcoes("instituicao", vagas.map((vaga) => vaga.instituicao).filter(Boolean));
  for (const [nome, valor] of new URLSearchParams(location.search)) {
    if (formulario.elements[nome]) formulario.elements[nome].value = valor;
  }

  formulario.addEventListener("input", () => desenhar(vagas));
  formulario.addEventListener("submit", (evento) => evento.preventDefault());
  document.querySelector("#limpar").addEventListener("click", () => {
    formulario.reset();
    desenhar(vagas);
    formulario.elements.q.focus();
  });
  desenhar(vagas);
} catch (erro) {
  console.error(erro);
  document.querySelector("#resumo").textContent =
    "Não foi possível carregar as vagas. Tente recarregar a página.";
}
