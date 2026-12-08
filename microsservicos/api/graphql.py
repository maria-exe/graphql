# Substituir todos os endpoints REST por um único endpoint GraphQL (/graphql).
# Implementar Queries para listar os produtos disponíveis em estoque.
# Implementar Mutations para criar pedidos, registrar interesse em promoções por categoria e cancelar interesse em promoções.

# bib externas
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import strawberry
from strawberry.fastapi import GraphQLRouter
from strawberry.scalars import JSON

from contextlib import asynccontextmanager
import threading, asyncio
# outros
from principal_service import Principal
import estado

service = Principal()

@asynccontextmanager
async def lifespan(app):
    estado.loop = asyncio.get_running_loop()
    threading.Thread(target=service.consumir_evento, daemon=True).start()
    yield

app = FastAPI (
    title="Palavra Sete", 
    version="1.0.0",
    description="API do Sebo Palavra Sete",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


# devolve objetos com mais de um campo - schema
@strawberry.type
class Livro: 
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
    id_livro: str | None
    titulo: str
    autor: str | None
    capa: str | None
    preco: float | None
    desconto: int
    preco_promocional: float | None

# queries



# mutations

# liberar CORS

app.include_router(GraphQLRouter(schema), prefix="/graphql")