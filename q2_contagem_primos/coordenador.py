import argparse
import json
import queue
import socket
import threading
import time
from typing import Optional, Tuple


class CoordenadorContagemPrimos:
    def __init__(self, n: int, tamanho_bloco: int, host: str = "127.0.0.1", port: int = 5002):
        self.n = n
        self.tamanho_bloco = tamanho_bloco
        self.host = host
        self.port = port

        self.fila_blocos: "queue.Queue[Tuple[int, int]]" = queue.Queue()
        self.total_blocos = 0
        self._gerar_blocos()

        self.lock = threading.Lock()
        self.blocos_concluidos = 0
        self.total_primos = 0
        self.clientes_conectados = 0
        self.evento_concluido = threading.Event()
        self.servidor_socket: Optional[socket.socket] = None
        self.tempo_inicio: float = 0.0
        self.tempo_fim: float = 0.0

    def _gerar_blocos(self) -> None:
        inicio = 1
        while inicio <= self.n:
            fim = min(inicio + self.tamanho_bloco - 1, self.n)
            self.fila_blocos.put((inicio, fim))
            self.total_blocos += 1
            inicio = fim + 1

    def _atender_trabalhador(self, conn: socket.socket, addr: Tuple[str, int]) -> None:
        bloco_atual: Optional[Tuple[int, int]] = None
        with self.lock:
            self.clientes_conectados += 1

        try:
            conn.settimeout(60.0)
            reader = conn.makefile("r", encoding="utf-8")
            writer = conn.makefile("w", encoding="utf-8")

            while not self.evento_concluido.is_set():
                linha = reader.readline()
                if not linha:
                    break

                msg = json.loads(linha.strip())
                tipo = msg.get("tipo")

                if tipo == "PEDIR_BLOCO":
                    try:
                        bloco_atual = self.fila_blocos.get_nowait()
                        resposta = {
                            "tipo": "BLOCO",
                            "inicio": bloco_atual[0],
                            "fim": bloco_atual[1],
                        }
                    except queue.Empty:
                        bloco_atual = None
                        resposta = {"tipo": "FIM"}

                    writer.write(json.dumps(resposta) + "\n")
                    writer.flush()

                    if resposta["tipo"] == "FIM":
                        break

                elif tipo == "RESULTADO":
                    contagem_parcial = int(msg["contagem_parcial"])
                    bloco_atual = None
                    with self.lock:
                        self.total_primos += contagem_parcial
                        self.blocos_concluidos += 1
                        if self.blocos_concluidos >= self.total_blocos:
                            self.tempo_fim = time.perf_counter()
                            self.evento_concluido.set()

        except (ConnectionError, TimeoutError, OSError, json.JSONDecodeError):
            if bloco_atual is not None:
                self.fila_blocos.put(bloco_atual)
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def iniciar(self, silencioso: bool = False) -> Tuple[int, float]:
        self.servidor_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.servidor_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.servidor_socket.bind((self.host, self.port))
        self.servidor_socket.listen(64)
        self.servidor_socket.settimeout(0.2)

        self.port = self.servidor_socket.getsockname()[1]

        if not silencioso:
            print(
                f"[Coordenador Q2] Escutando em {self.host}:{self.port} | "
                f"N={self.n:,} | Blocos={self.total_blocos} (tam={self.tamanho_bloco:,})"
            )

        self.tempo_inicio = time.perf_counter()
        threads = []

        try:
            while not self.evento_concluido.is_set():
                try:
                    conn, addr = self.servidor_socket.accept()
                    t = threading.Thread(
                        target=self._atender_trabalhador, args=(conn, addr), daemon=True
                    )
                    t.start()
                    threads.append(t)
                except socket.timeout:
                    continue
        finally:
            for t in threads:
                t.join(timeout=2.0)
            self.servidor_socket.close()

        duracao = (self.tempo_fim or time.perf_counter()) - self.tempo_inicio
        if not silencioso:
            print(
                f"[Coordenador Q2] Concluído em {duracao:.4f}s | "
                f"Total de Primos = {self.total_primos:,}"
            )
        return self.total_primos, duracao


def main() -> None:
    parser = argparse.ArgumentParser(description="Coordenador TCP - Contagem de Primos (Q2)")
    parser.add_argument("--n", type=int, default=1_500_000, help="Limite superior N do intervalo [1, N]")
    parser.add_argument("--bloco", type=int, default=25_000, help="Tamanho de cada bloco")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Endereço IP de escuta")
    parser.add_argument("--port", type=int, default=5002, help="Porta TCP")
    args = parser.parse_args()

    coord = CoordenadorContagemPrimos(args.n, args.bloco, args.host, args.port)
    coord.iniciar()


if __name__ == "__main__":
    main()
