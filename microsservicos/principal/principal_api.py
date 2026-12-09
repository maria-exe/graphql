import re, asyncio, httpx
import threading
from contextlib import asynccontextmanager
from typing import AsyncGenerator
 
import strawberry
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from graphql import GraphQLError
from strawberry.fastapi import GraphQLRouter
from strawberry.scalars import JSON
 
import estado
from principal_service import Principal

service = Principal()

@asynccontextmanager
async def lifespan(app):
    estado.loop = asyncio.get_running_loop()
    threading.Thread(target=service.consumir_evento, daemon=True).start()
    yield

# query e url do estoque :P
URL_ESTOQUE  = "http://localhost:8080/graphql"
QUERY = """
query {
  consultarEstoque { produtos { id titulo autor categoria preco quantidade capa } }
}
"""

def valida_email(email):
    return bool(re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email))

@strawberry.type
class Livro: # igual do estoque 
    id: str 
    titulo: str 
    autor: str 
    categoria: str 
    preco: float 
    quantidade: int 
    capa: str 

@strawberry.type
class PedidoCriado: 
    id_pedido: str 
    status: str 

@strawberry.type
class EventoPedido:
    id_pedido: str
    evento: str
    status: str
    url_pagamento: str | None = None
    nota_fiscal: JSON | None = None

@strawberry.type
class Promocao:
    categoria: str
    titulo: str
    desconto: int

@strawberry.input
class PedidoInput:
    id_livro: str
    quantidade: int

@strawberry.type
class Query:
    @strawberry.field 
    async def livros(self) -> list[Livro]: # mudar função !
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.post(URL_ESTOQUE, json={"query": QUERY})
                resp.raise_for_status()
                corpo = resp.json()
        
        except httpx.HTTPError as exc:
            raise GraphQLError("Erro ao consultar estoque") from exc
    
        if corpo.get("errors"):
            raise GraphQLError("Estoque retornou erro: " + corpo["errors"][0]["message"])
    
        itens = corpo["data"]["consultarEstoque"]["produtos"]
        return [Livro(**i) for i in itens]

@strawberry.type
class Mutation:
    @strawberry.mutation
    async def criar_pedido(self, produtos: list[PedidoInput]) -> PedidoCriado:
        if any(p.quantidade <= 0 for p in produtos):
            raise GraphQLError("Quantidade deve ser maior que zero")

        lista = [{"id_livro": p.id_livro, "quantidade": p.quantidade} for p in produtos]
        
        try:
            id_pedido = await asyncio.to_thread(service.criar_pedido, lista)
        except Exception as exc:
            raise GraphQLError(str(exc))
        
        return PedidoCriado(id_pedido=id_pedido, status="criado")
 
    @strawberry.mutation
    async def cancelar_pedido(self, id_pedido: str) -> str:
        resultado = await asyncio.to_thread(service.cancela_pedido, id_pedido)
        if resultado == "nao_encontrado":
            raise GraphQLError("Pedido não encontrado")
        if resultado == "ja_excluido":
            raise GraphQLError("Pedido já cancelado")
        
        return "Pedido cancelado"
 
    @strawberry.mutation
    async def registrar_interesse(self, email: str, categorias: list[str]) -> str:
        if not valida_email(email):
            raise GraphQLError("E-mail invalido")
        
        if not categorias:
            raise GraphQLError("Informe ao menos uma categoria")
        
        await asyncio.to_thread(service.publicar_evento, {"email": email, "categorias": categorias}, "interesse.promocao")
        return "interesse registrado"
 
    @strawberry.mutation
    async def cancelar_interesse(self, email: str, categorias: list[str] | None = None) -> str:
        if not valida_email(email):
            raise GraphQLError("E-mail invalido")
        
        await asyncio.to_thread(service.publicar_evento, {"email": email, "categorias": categorias or []}, "interesse.cancelado")
        return "interesse cancelado"

@strawberry.type
class Subscription:
    @strawberry.subscription
    async def pedido_atualizado(self, id_pedido: str) -> AsyncGenerator[EventoPedido, None]:
        fila = asyncio.Queue()
        for msg in list(estado.historico.get(id_pedido, [])):   
            fila.put_nowait(msg)
        estado.clientes_pedido.setdefault(id_pedido, []).append(fila)
        try:
            while True:
                m = await fila.get()
                yield EventoPedido(
                    id_pedido=m["id_pedido"], evento=m["evento"], status=m["status"],
                    url_pagamento=m.get("url_pagamento"), nota_fiscal=m.get("nota_fiscal"),
                )
        finally:
            filas = estado.clientes_pedido.get(id_pedido, [])
            if fila in filas:
                filas.remove(fila)
            if not filas:
                estado.clientes_pedido.pop(id_pedido, None)
 
    @strawberry.subscription
    async def promocao_gerada(self, email: str) -> AsyncGenerator[Promocao, None]:
        if not valida_email(email):
            raise GraphQLError("E-mail inválido")
        entrada = (email.strip().lower(), asyncio.Queue())
        estado.clientes_promocao.append(entrada)
        try:
            while True:
                p = await entrada[1].get()
                yield Promocao(categoria=p["categoria"], titulo=p["titulo"], desconto=p["desconto"])
        finally:
            if entrada in estado.clientes_promocao:
                estado.clientes_promocao.remove(entrada)
 
 
schema = strawberry.Schema(query=Query, mutation=Mutation, subscription=Subscription)
 
app = FastAPI(
    title="Palavra Sete",
    version="2.0.0",
    description="API do Sebo Palavra Sete (GraphQL)",
    lifespan=lifespan,
)
 
# liberar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    GraphQLRouter(
        schema,
        allowed_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    ),
    prefix="/graphql",
)
 
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)