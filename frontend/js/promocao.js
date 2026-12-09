const botaoInteresse = document.querySelector(".botao-interesse");
const botaoCancelamento = document.getElementById("botaoCancelaInteresse");
const inputEmail = document.getElementById("email");

const CHAVE_EMAIL = "pagina-sete:email";

const MUTATION_REGISTRAR = `
  mutation Registrar($email: String!, $categorias: [String!]!) {
    registrarInteresse(email: $email, categorias: $categorias)
  }`;

const MUTATION_CANCELAR = `
  mutation Cancelar($email: String!, $categorias: [String!]) {
    cancelarInteresse(email: $email, categorias: $categorias)
  }`;

const SUBSCRIPTION_PROMOCAO = `
  subscription Promocao($email: String!) {
    promocaoGerada(email: $email) {
      categoria titulo autor capa preco desconto precoPromocional
    }
  }`;

let encerrarPromocoes = null;
let emailAssinado = null;

function lerCategoriasSelecionadas() {
  return [...document.querySelectorAll('input[name="genero"]:checked')]
    .map(c => c.value);
}

// mutations
async function enviarInteresse(email, categorias) {
  await gql(MUTATION_REGISTRAR, { email, categorias });
}

async function cancelaInteresse(email, categorias) {
  await gql(MUTATION_CANCELAR, { email, categorias });
}

// subscription de promocoes (o servidor so entrega o que bate com as categorias do e-mail)
function assinarPromocoes(email) {
  if (emailAssinado === email) return;
  if (encerrarPromocoes) encerrarPromocoes();

  emailAssinado = email;
  encerrarPromocoes = gqlSubscribe(
    SUBSCRIPTION_PROMOCAO,
    { email },
    (dados) => mostrarPromocao(dados.promocaoGerada),
    (erro) => console.warn("Subscription de promoções:", erro)
  );

  try {
    localStorage.setItem(CHAVE_EMAIL, email);
  } catch (erro) {
    console.warn("Não foi possível salvar o e-mail:", erro);
  }
}

// aviso na tela (usa #avisos se existir; senao cria o container)
function containerAvisos() {
  let el = document.getElementById("avisos");
  if (!el) {
    el = document.createElement("div");
    el.id = "avisos";
    el.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:1000;display:flex;flex-direction:column;gap:8px;max-width:320px;";
    document.body.appendChild(el);
  }
  return el;
}

function mostrarPromocao(p) {
  const aviso = document.createElement("div");
  aviso.className = "aviso-promocao";
  aviso.style.cssText = "background:#fff;border:1px solid #ccc;border-radius:8px;padding:12px;box-shadow:0 2px 8px rgba(0,0,0,.2);";

  const titulo = document.createElement("strong");
  titulo.textContent = `Promoção de ${p.categoria}: ${p.desconto}% off!`;

  const livro = document.createElement("p");
  livro.textContent = p.precoPromocional != null
    ? `${p.titulo} por ${formatarPreco(p.precoPromocional)}`
    : p.titulo;

  aviso.append(titulo, livro);
  containerAvisos().appendChild(aviso);
  setTimeout(() => aviso.remove(), 10000);
}

// botoes
botaoInteresse.addEventListener("click", async () => {
  if (!inputEmail.reportValidity()) return;   

  const categorias = lerCategoriasSelecionadas();
  if (categorias.length === 0) {
    alert("Escolha pelo menos uma categoria.");
    return;
  }

  botaoInteresse.disabled = true;   
  try {
    const email = inputEmail.value.trim();
    await enviarInteresse(email, categorias);
    assinarPromocoes(email.toLowerCase());
    alert("Inscrição feita!");
  } catch (erro) {
    console.error("Erro ao enviar:", erro);
    alert("Não foi possível concluir a inscrição. Tente novamente.");
  } finally {
    botaoInteresse.disabled = false;
  }
});

botaoCancelamento.addEventListener("click", async () => {
  if (!inputEmail.reportValidity()) return;   

  const categorias = lerCategoriasSelecionadas();
  if (categorias.length === 0) {
    alert("Escolha pelo menos uma categoria.");
    return;
  }

  botaoCancelamento.disabled = true;   
  try {
    await cancelaInteresse(inputEmail.value.trim(), categorias);
    alert("Cancelamento concluido :(");
  } catch (erro) {
    console.error("Erro ao enviar:", erro);
    alert("Não foi possível concluir o cancelamento. Tente novamente.");
  } finally {
    botaoCancelamento.disabled = false;
  }
});

// retoma a assinatura se o usuario ja se inscreveu antes
try {
  const salvo = localStorage.getItem(CHAVE_EMAIL);
  if (salvo) assinarPromocoes(salvo);
} catch (erro) {
  console.warn("Não foi possível ler o e-mail salvo:", erro);
}