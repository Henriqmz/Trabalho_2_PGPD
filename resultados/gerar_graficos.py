import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ESTILOS = {
    "concorrente": {"label": "Concorrente (Threads)", "cor": "#E74C3C", "marcador": "o"},
    "paralela_sem_afinidade": {"label": "Paralela sem Afinidade", "cor": "#2980B9", "marcador": "s"},
    "paralela_com_afinidade": {"label": "Paralela com Afinidade", "cor": "#27AE60", "marcador": "^"},
}


def gerar_graficos_questao(json_path: Path, prefixo: str, titulo_base: str) -> None:
    dados = json.loads(json_path.read_text(encoding="utf-8"))
    medicoes = dados["medicoes"]
    clientes = sorted({m["num_clientes"] for m in medicoes})
    out_dir = json_path.parent

    plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#CCCCCC"})

    fig, ax = plt.subplots(figsize=(8.5, 4.8), dpi=200)
    x = np.arange(len(clientes))
    largura = 0.25

    for idx, (modo, estilo) in enumerate(ESTILOS.items()):
        tempos = [
            next(m["media_s"] for m in medicoes if m["modo"] == modo and m["num_clientes"] == c)
            for c in clientes
        ]
        desvios = [
            next(m["desvio_s"] for m in medicoes if m["modo"] == modo and m["num_clientes"] == c)
            for c in clientes
        ]
        barras = ax.bar(
            x + (idx - 1) * largura,
            tempos,
            largura,
            yerr=desvios,
            capsize=3,
            label=estilo["label"],
            color=estilo["cor"],
            alpha=0.92,
        )
        for barra in barras:
            h = barra.get_height()
            ax.annotate(
                f"{h:.2f}s",
                xy=(barra.get_x() + barra.get_width() / 2, h),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
            )

    ax.set_title(f"{titulo_base} — Tempo Médio de Execução (N = {dados['n']:,})", fontweight="bold", pad=12)
    ax.set_xlabel("Número de Clientes (Trabalhadores TCP)")
    ax.set_ylabel("Tempo Médio (segundos)")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{c} cliente{'s' if c > 1 else ''}" for c in clientes])
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)
    ax.legend(frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(out_dir / f"grafico_{prefixo}_tempo.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.5, 4.8), dpi=200)
    ax.plot(clientes, clientes, linestyle="--", color="#7F8C8D", linewidth=1.5, label="Speedup Ideal (Linear)")

    for modo, estilo in ESTILOS.items():
        speedups = [
            next(m["speedup"] for m in medicoes if m["modo"] == modo and m["num_clientes"] == c)
            for c in clientes
        ]
        ax.plot(
            clientes,
            speedups,
            marker=estilo["marcador"],
            linewidth=2.3,
            markersize=7,
            color=estilo["cor"],
            label=estilo["label"],
        )
        for c, sp in zip(clientes, speedups):
            ax.annotate(
                f"{sp:.2f}x",
                xy=(c, sp),
                xytext=(0, 7),
                textcoords="offset points",
                ha="center",
                fontsize=8.5,
                fontweight="bold",
                color=estilo["cor"],
            )

    ax.set_title(f"{titulo_base} — Speedup por Número de Clientes", fontweight="bold", pad=12)
    ax.set_xlabel("Número de Clientes (Trabalhadores TCP)")
    ax.set_ylabel("Speedup (T₁ / Tₙ)")
    ax.set_xticks(clientes)
    ax.set_ylim(0, max(clientes) + 0.8)
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend(frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(out_dir / f"grafico_{prefixo}_speedup.png")
    plt.close(fig)
    print(f"Gráficos gerados para {prefixo} em {out_dir}")


def main() -> None:
    base = Path(__file__).resolve().parent
    gerar_graficos_questao(base / "resultados_q1.json", "q1", "Questão 1: Soma dos Quadrados")
    gerar_graficos_questao(base / "resultados_q2.json", "q2", "Questão 2: Contagem de Primos")


if __name__ == "__main__":
    main()
