import { carregarDados, criar, formatarData, plural } from "./comum.js";

const tabela = document.querySelector("#fontes");
const dataCurta = { day: "2-digit", month: "2-digit", year: "numeric" };

function mostrarVerificacao(fonte) {
  const celula = criar("td", formatarData(fonte.verificada_em, dataCurta));
  if (!fonte.lida) celula.append(criar("p", "Sem leitura desde então", "notas"));
  return celula;
}

function avisarFalhas(fontes) {
  const falhas = fontes.filter((fonte) => !fonte.lida).length;
  if (!falhas) return;
  const aviso = document.querySelector("#nao-lidas");
  aviso.textContent = `Na última consulta, não conseguimos ler ${plural(falhas, "fonte", "fontes")}. ` +
    "As vagas que já tínhamos delas continuam na lista, mas podem faltar as mais novas.";
  aviso.hidden = false;
}

try {
  const { fontes } = await carregarDados();
  avisarFalhas(fontes);
  tabela.replaceChildren(...fontes.map((fonte) => {
    const linha = criar("tr");
    const nome = criar("th");
    nome.scope = "row";
    const link = criar("a", fonte.nome);
    link.href = fonte.link;
    nome.append(link);
    linha.append(nome, criar("td", fonte.cobre), criar("td", formatarData(fonte.desde, dataCurta)),
      mostrarVerificacao(fonte), criar("td", String(fonte.vagas), "numero"));
    return linha;
  }));
} catch (erro) {
  console.error(erro);
  tabela.querySelector("td").textContent = "Não foi possível carregar as fontes. Tente recarregar a página.";
}
