import { carregarDados, criar, formatarData } from "./comum.js";

const tabela = document.querySelector("#fontes");
const dataCurta = { day: "2-digit", month: "2-digit", year: "numeric" };

try {
  const { fontes } = await carregarDados();
  tabela.replaceChildren(...fontes.map((fonte) => {
    const linha = criar("tr");
    const nome = criar("th");
    nome.scope = "row";
    const link = criar("a", fonte.nome);
    link.href = fonte.link;
    nome.append(link);
    linha.append(nome, criar("td", fonte.cobre), criar("td", formatarData(fonte.desde, dataCurta)),
      criar("td", formatarData(fonte.verificada_em, dataCurta)), criar("td", String(fonte.vagas), "numero"));
    return linha;
  }));
} catch (erro) {
  console.error(erro);
  tabela.querySelector("td").textContent = "Não foi possível carregar as fontes. Tente recarregar a página.";
}
