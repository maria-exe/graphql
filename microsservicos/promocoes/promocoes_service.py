import random, time, threading
import sys, os

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import shared.rabbitmq as rabbit
import bd.clientes_bd as bd

import requests

url_estoque = "http://localhost:8080/graphql"
# oq nos quer receber
query_produtos = """
    query {
        consultarEstoque { produtos { id titulo autor categoria preco quantidade capa } }
    }
"""

class Promocoes: 
    def __init__(self):
        self.connection, self.channel = rabbit.conectar()
        rabbit.exchange_promocoes(self.channel)
        
        dir_atual = os.path.dirname(os.path.abspath(__file__))
        
        self.servico = "promocoes"
        self.queue_name = "promocoes_queue"

        self.caminho_publico = os.path.join(dir_atual, "public_keys")
        self.caminho_privado = os.path.join(dir_atual, "private_keys", "private_key.der")

    def get_produtos(self): # pega os produtos - mudar para consumir graphql do estoque
        try:
            response = requests.post(url_estoque, json={"query": query_produtos}, timeout=5)
            response.raise_for_status()
            corpo = response.json()

            if corpo.get("errors"):
                print(f"Estoque retornou erro: {corpo['errors'][0]['message']}")
                return []

            return corpo["data"]["consultarEstoque"]["produtos"]
        except Exception as e:
            print(f"Erro ao acessar estoque: {e}")
        return []
    
    def consumir_evento(self):
        binding_keys = ["interesse.promocao", "interesse.cancelado"]
        rabbit.binding(self.channel, self.queue_name, binding_keys, "eCommerce")
        rabbit.consumir(self.channel, self.queue_name, self.callback, self.caminho_publico)

    def publicar_evento(self, mensagem, routing_key):
        conn, ch = rabbit.conectar()
        try:
            rabbit.exchange_ecommercie(ch)
            rabbit.publicar(ch, self.servico, self.caminho_privado, "eCommerce", routing_key, mensagem)
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def gera_promocao(self, produtos, categoria, emails):
        candidatos = [produto for produto in produtos
                    if produto["categoria"].lower() == categoria and produto["quantidade"] > 0]
        
        if not candidatos:
            return

        livro = random.choice(candidatos)
        desconto = random.randint(20, 80)

        promocao = {
            "categoria": categoria,
            "titulo": livro["titulo"],
            "desconto": desconto,
            "emails": emails,
        }
        self.publicar_evento(promocao, "promocao.gerada")

    def callback(self, ch, chave, dados): # precisa registrar email ainda?]
        email = dados["email"]
        categorias = dados.get("categorias") 

        if chave == "interesse.promocao":
            for categoria in categorias:
                bd.registra(email, categoria)

        elif chave == "interesse.cancelado":
            if categorias:
                for categoria in categorias:
                    bd.apaga_registro(email, categoria)
            else:
                bd.apaga_registro(email, None)  

    def envio_periodico(self, intervalo_segundos=30):
        while True:
            time.sleep(intervalo_segundos)
            try:
                por_categoria = {}
                for email, categoria in bd.interesses():  
                    por_categoria.setdefault(categoria.lower(), []).append(email)

                if not por_categoria:
                    continue

                produtos = self.get_produtos()
                for categoria, emails in por_categoria.items():
                    self.gera_promocao(produtos, categoria, emails)
                    time.sleep(0.5)
            except Exception as e:
                print(f"Erro ao gerar promoções: {e}")  


def main(): 
    promocoes = Promocoes()
    
    thread_loop = threading.Thread(
        target=promocoes.envio_periodico, 
        args=(15,), 
        daemon=True
    )
    thread_loop.start()
    promocoes.consumir_evento()

if __name__ == "__main__":
    main()