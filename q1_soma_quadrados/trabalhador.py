import argparse
import ctypes
import json
import os
import socket
import sys


def definir_afinidade_cpu(nucleo: int) -> bool:
    try:
        import psutil
        psutil.Process(os.getpid()).cpu_affinity([nucleo])
        return True
    except Exception:
        pass

    if sys.platform == "win32":
        try:
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetCurrentProcess()
            mask = ctypes.c_size_t(1 << nucleo)
            res = kernel32.SetProcessAffinityMask(handle, mask)
            return bool(res)
        except Exception:
            return False
    else:
        try:
            os.sched_setaffinity(0, {nucleo})
            return True
        except Exception:
            return False


def soma_quadrados_laco(inicio: int, fim: int) -> int:
    soma = 0
    for i in range(inicio, fim + 1):
        soma += i * i
    return soma


def executar_trabalhador(
    host: str,
    port: int,
    worker_id: int = 0,
    afinidade_nucleo: int = -1,
    silencioso: bool = False,
) -> int:
    if afinidade_nucleo >= 0:
        definir_afinidade_cpu(afinidade_nucleo)

    blocos_processados = 0
    try:
        with socket.create_connection((host, port), timeout=30.0) as sock:
            reader = sock.makefile("r", encoding="utf-8")
            writer = sock.makefile("w", encoding="utf-8")

            while True:
                writer.write(json.dumps({"tipo": "PEDIR_BLOCO", "worker_id": worker_id}) + "\n")
                writer.flush()

                linha = reader.readline()
                if not linha:
                    break

                msg = json.loads(linha.strip())
                if msg.get("tipo") == "FIM":
                    break

                inicio = int(msg["inicio"])
                fim = int(msg["fim"])
                parcial = soma_quadrados_laco(inicio, fim)
                blocos_processados += 1

                writer.write(
                    json.dumps(
                        {
                            "tipo": "RESULTADO",
                            "worker_id": worker_id,
                            "inicio": inicio,
                            "fim": fim,
                            "soma_parcial": str(parcial),
                        }
                    )
                    + "\n"
                )
                writer.flush()
    except (ConnectionError, OSError):
        pass

    if not silencioso:
        af_str = f"núcleo {afinidade_nucleo}" if afinidade_nucleo >= 0 else "sem afinidade"
        print(f"[Trabalhador Q1 #{worker_id}] Finalizado ({af_str}) | Blocos: {blocos_processados}")
    return blocos_processados


def main() -> None:
    parser = argparse.ArgumentParser(description="Trabalhador TCP - Soma dos Quadrados (Q1)")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="IP do coordenador")
    parser.add_argument("--port", type=int, default=5001, help="Porta TCP do coordenador")
    parser.add_argument("--id", type=int, default=0, help="Identificador do trabalhador")
    parser.add_argument(
        "--afinidade",
        type=int,
        default=-1,
        help="Índice do núcleo de CPU para fixar afinidade (-1 = sem afinidade)",
    )
    args = parser.parse_args()

    executar_trabalhador(args.host, args.port, args.id, args.afinidade)


if __name__ == "__main__":
    main()
