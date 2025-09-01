from http.server import BaseHTTPRequestHandler, HTTPServer
import psycopg2
import boto3
import json
import os
#precisa usar o venv para poder rodar  python3 -m venv venv   source venv/bin/activate   pip install psycopg2-binary boto3
PORT = 5000

# Configurações do RDS (painel da AWS)
DB_HOST = os.getenv("DB_HOST", "seu-endpoint-rds")
DB_NAME = os.getenv("DB_NAME", "meubanco")
DB_USER = os.getenv("DB_USER", "usuario")
DB_PASS = os.getenv("DB_PASS", "senha")

# Configuração do SQS
sqs = boto3.client("sqs", region_name="us-east-1")  # verificar a regiao
SQS_URL = os.getenv("SQS_URL", "url-da-sua-fila")

class SimpleHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        """Rota GET padrão"""
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        message = {"message": "RDS + SQS"}
        self.wfile.write(json.dumps(message).encode("utf-8"))

    def do_POST(self):
        """Tratar requisições POST"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode("utf-8"))
        except:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"JSON invalido")
            return

        # Se for /add a informaçãoo é salva no banco
        if self.path == "/add":
            nome = data.get("nome", "SemNome")
            try:
                conn = psycopg2.connect(
                    host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS
                )
                cur = conn.cursor()
                cur.execute("INSERT INTO usuarios (nome) VALUES (%s)", (nome,))
                conn.commit()
                cur.close()
                conn.close()

                self.send_response(200)
                self.end_headers()
                self.wfile.write(f"Usuário {nome} adicionado no RDS!".encode("utf-8"))

            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(f"Erro no RDS: {str(e)}".encode("utf-8"))

        # Se for /queue envia para a fila SQS
        elif self.path == "/queue":
            mensagem = data.get("mensagem", "Mensagem vazia")
            try:
                sqs.send_message(QueueUrl=SQS_URL, MessageBody=mensagem)
                self.send_response(200)
                self.end_headers()
                self.wfile.write(f"Mensagem enviada ao SQS: {mensagem}".encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(f"Erro no SQS: {str(e)}".encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Rota nao encontrada")

if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PORT), SimpleHandler)
    print(f"Servidor rodando em http://0.0.0.0:{PORT}")
    server.serve_forever()