// Funções usadas pelas páginas do site.

export async function carregarDados() {
  const resposta = await fetch("dados.json", { cache: "no-cache" });
  if (!resposta.ok) throw new Error(`dados.json: ${resposta.status}`);
  return resposta.json();
}

// As datas são dias, não horas. Usar UTC evita que o fuso de quem visita mude o dia.
const emDias = (data) => Date.parse(`${data}T00:00:00Z`) / 86_400_000;

export const diasEntre = (inicio, fim) => emDias(fim) - emDias(inicio);

// Os prazos são de Portugal: "hoje" é o dia em Lisboa, onde quer que a pessoa esteja.
export const hojeEmLisboa = () =>
  new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Lisbon" }).format(new Date());

export function formatarData(data, opcoes = { day: "numeric", month: "long", year: "numeric" }) {
  return new Intl.DateTimeFormat("pt-PT", { timeZone: "UTC", ...opcoes })
    .format(new Date(`${data}T00:00:00Z`));
}

export const numero = new Intl.NumberFormat("pt-PT", { maximumFractionDigits: 1 });

export const plural = (n, um, muitos) => `${numero.format(n)} ${n === 1 ? um : muitos}`;

// Cria um elemento só com texto. Nunca usamos innerHTML: os textos vêm de outros
// sites e não podem virar código dentro da nossa página.
export function criar(etiqueta, texto = "", classe = "") {
  const elemento = document.createElement(etiqueta);
  if (texto) elemento.textContent = texto;
  if (classe) elemento.className = classe;
  return elemento;
}
