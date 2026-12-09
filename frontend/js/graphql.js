const baseUrl = "http://localhost:8000";
const GRAPHQL_HTTP = `${baseUrl}/graphql`;
const GRAPHQL_WS = "ws://localhost:8000/graphql";

async function gql(query, variables = {}) {
  const resp = await fetch(GRAPHQL_HTTP, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, variables }),
  });
  if (!resp.ok) throw new Error(`Erro HTTP ${resp.status}`);

  const corpo = await resp.json();
  if (corpo.errors && corpo.errors.length) throw new Error(corpo.errors[0].message);
  return corpo.data;
}

const wsClient = graphqlWs.createClient({ url: GRAPHQL_WS, retryAttempts: 10 });
function gqlSubscribe(query, variables, onData, onError) {
  return wsClient.subscribe(
    { query, variables },
    {
      next: (res) => {
        if (res.errors && res.errors.length) {
          if (onError) onError(new Error(res.errors[0].message));
        } else {
          onData(res.data);
        }
      },
      error: (erro) => { if (onError) onError(erro); },
      complete: () => {},
    }
  );
}