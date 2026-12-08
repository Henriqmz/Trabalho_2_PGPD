import json
import multiprocessing
import os
import platform
import statistics
import threading
import time
from pathlib import Path

from coordenador import CoordenadorContagemPrimos
from trabalhador import executar_trabalhador


def _worker_processo(host: str, port: int, wid: int, afinidade: int) -> None:
    executar_trabalhador(host, port, worker_id=wid, afinidade_nucleo=afinidade, silencioso=True)


def executar_cenario(n: int, tamanho_bloco: int, modo: str, num_clientes: int, esperado: int) -> dict:
    coord = CoordenadorContagemPrimos(n=n, tamanho_bloco=tamanho_bloco, host="127.0.0.1", port=0)
    resultado_coord = {}

    def rodar_coord():
        total, dur = coord.iniciar(silencioso=True)
        resultado_coord["total_primos"] = total
        resultado_coord["duracao_coord"] = dur

    t_coord = threading.Thread(target=rodar_coord, daemon=True)
    t_coord.start()

    while coord.port == 0:
        time.sleep(0.01)

    num_cpus_logicos = os.cpu_count() or 4
    nucleos_fisicos = [i for i in range(0, num_cpus_logicos, 2)]
    if len(nucleos_fisicos) < num_clientes:
        nucleos_fisicos = list(range(num_cpus_logicos))

    t0 = time.perf_counter()

    if modo == "concorrente":
        threads = []
        for i in range(num_clientes):
            t = threading.Thread(
                target=executar_trabalhador,
                args=("127.0.0.1", coord.port, i, -1, True),
            )
            t.start()
            threads.append(t)
        for t in threads:
            t.join()

    elif modo in ("paralela_sem_afinidade", "paralela_com_afinidade"):
        processos = []
        for i in range(num_clientes):
            af = nucleos_fisicos[i % len(nucleos_fisicos)] if modo == "paralela_com_afinidade" else -1
            p = multiprocessing.Process(
                target=_worker_processo,
                args=("127.0.0.1", coord.port, i, af),
            )
            p.start()
            processos.append(p)
        for p in processos:
            p.join()
    else:
        raise ValueError(f"Modo desconhecido: {modo}")

    t_coord.join()
    duracao_total = time.perf_counter() - t0

    assert resultado_coord["total_primos"] == esperado, (
        f"Erro na contagem de primos! Obtido={resultado_coord['total_primos']} != Esperado={esperado}"
    )

    return {
        "modo": modo,
        "num_clientes": num_clientes,
        "duracao_s": duracao_total,
        "total_primos": resultado_coord["total_primos"],
    }


def main() -> None:
    N = 1_500_000
    ESPERADO_PRIMOS = 114_155
    TAMANHO_BLOCO = 25_000
    CLIENTES = [1, 2, 4, 6]
    MODOS = ["concorrente", "paralela_sem_afinidade", "paralela_com_afinidade"]
    REPETICOES = 2

    print(f"=== BENCHMARK Q2: CONTAGEM DE PRIMOS (N={N:,}, Bloco={TAMANHO_BLOCO:,}) ===")
    resultados = {
        "questao": "Q2 - Contagem de Primos",
        "n": N,
        "tamanho_bloco": TAMANHO_BLOCO,
        "repeticoes": REPETICOES,
        "sistema": {
            "os": platform.platform(),
            "cpu_logicos": os.cpu_count(),
            "python": platform.python_version(),
        },
        "medicoes": [],
    }

    for modo in MODOS:
        for c in CLIENTES:
            tempos = []
            total_primos = 0
            for rep in range(REPETICOES):
                res = executar_cenario(N, TAMANHO_BLOCO, modo, c, ESPERADO_PRIMOS)
                tempos.append(res["duracao_s"])
                total_primos = res["total_primos"]
            media = statistics.mean(tempos)
            desvio = statistics.stdev(tempos) if len(tempos) > 1 else 0.0
            print(
                f"Modo={modo:23s} | Clientes={c} | "
                f"Média={media:.4f}s (desvio={desvio:.4f}s) | Primos={total_primos:,}"
            )
            resultados["medicoes"].append(
                {
                    "modo": modo,
                    "num_clientes": c,
                    "tempos_s": [round(x, 4) for x in tempos],
                    "media_s": round(media, 4),
                    "desvio_s": round(desvio, 4),
                    "total_primos": total_primos,
                }
            )

    baseline = next(
        m["media_s"]
        for m in resultados["medicoes"]
        if m["modo"] == "concorrente" and m["num_clientes"] == 1
    )
    for m in resultados["medicoes"]:
        speedup = baseline / m["media_s"]
        eficiencia = (speedup / m["num_clientes"]) * 100.0
        m["speedup"] = round(speedup, 2)
        m["eficiencia_pct"] = round(eficiencia, 1)

    out_dir = Path(__file__).resolve().parent.parent / "resultados"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "resultados_q2.json"
    out_file.write_text(json.dumps(resultados, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nResultados salvos em: {out_file}")


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
