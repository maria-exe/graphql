import uvicorn, httpx
import strawberry

from strawberry.fastapi import GraphQLRouter
from typing import List
from fastapi import FastAPI
from graphql import GraphQLError
from bd import estoque_bd as bd

# define a estrutura do dado
@strawberry.type
class Livro: 
    id: str 
    titulo: str 
    autor: str 
    categoria: str 
    preco: float 
    quantidade: int 
    capa: str 

@strawberry.type  # define a estrutura dos dados retornados
class RetornoEstoque: 
    produtos: List[Livro]

# para consulta dos produtos (livros)
@strawberry.type
class Query: 
    @strawberry.field # tipo metodo
    def consultar_estoque(self) -> RetornoEstoque:
        try: 
            produtos = bd.consulta_produtos() # consulta produtos em estoque
            produtos_disponiveis = [
                Livro(
                    id=p[0],
                    titulo=p[1],
                    autor=p[2],
                    categoria=p[3],
                    preco=p[4],
                    quantidade=p[5],
                    capa=p[6],
                )
                for p in produtos
            ]
            return RetornoEstoque(produtos=produtos_disponiveis)
        except Exception:
            raise GraphQLError("Erro ao acessar banco de dados")

schema = strawberry.Schema(query=Query)

app = FastAPI(
    title="Estoque da Palavra Sete",
    description="API dos produtos em estoque da sebo Palavra Sete"
)

app.include_router(GraphQLRouter(schema), prefix="/graphql")
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)