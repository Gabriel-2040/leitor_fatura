from typing import List, Dict, Any
import plotly.graph_objects as go

# Paleta geométrica Bauhaus (Amarelo, Azul, Vermelho, Branco e escalas estruturais)
BAUHAUS_PALETTE = [
    "#eee41f",  # Amarelo Bauhaus
    "#005eb8",  # Azul Bauhaus
    "#e1251b",  # Vermelho Bauhaus
    "#f5f5f0",  # Off-white
    "#71717a",  # Cinza neutro
    "#ca8a04",  # Ocre
    "#2563eb",  # Azul cobalto
    "#991b1b",  # Vermelho escuro
    "#d4d4d8",  # Cinza claro
    "#3f3f46",  # Grafite
    "#facc15",  # Amarelo claro
]

BAUHAUS_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Jost, Inter, sans-serif", color="#f5f5f0"),
    margin=dict(t=24, b=30, l=20, r=20),
)


def render_category_donut_chart(by_category: List[Dict[str, Any]]) -> go.Figure:
    """Gera um gráfico de rosca (donut chart) em paleta Bauhaus por macrocategoria."""
    if not by_category:
        fig = go.Figure()
        fig.update_layout(
            **BAUHAUS_LAYOUT,
            annotations=[
                dict(
                    text="SEM DADOS DE CATEGORIAS",
                    x=0.5,
                    y=0.5,
                    showarrow=False,
                    font=dict(size=16, color="#a1a1aa"),
                )
            ],
        )
        return fig

    filtered = [c for c in by_category if c["amount"] > 0]
    labels = [c["name"] for c in filtered]
    values = [c["amount"] for c in filtered]
    colors = [BAUHAUS_PALETTE[i % len(BAUHAUS_PALETTE)] for i in range(len(filtered))]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.56,
                marker=dict(colors=colors, line=dict(color="#000000", width=3)),
                textinfo="percent",
                textposition="inside",
                insidetextorientation="radial",
                hovertemplate="<b>%{label}</b><br>R$ %{value:,.2f}<br>(%{percent})<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        **BAUHAUS_LAYOUT,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.25,
            xanchor="center",
            x=0.5,
            font=dict(size=13, color="#d4d4d8"),
        ),
        height=380,
    )
    return fig


def render_monthly_history_chart(monthly_history: List[Dict[str, Any]]) -> go.Figure:
    """Gera um gráfico de barras geométrico com a evolução histórica das faturas."""
    if not monthly_history:
        fig = go.Figure()
        fig.update_layout(
            **BAUHAUS_LAYOUT,
            annotations=[
                dict(
                    text="NENHUMA FATURA HISTÓRICA DISPONÍVEL",
                    x=0.5,
                    y=0.5,
                    showarrow=False,
                    font=dict(size=13, color="#a1a1aa"),
                )
            ],
        )
        return fig

    x_labels = [h["label"] for h in monthly_history]
    y_values = [h["amount"] for h in monthly_history]
    institutions = [h["institution"] for h in monthly_history]

    # Alterna entre Amarelo Bauhaus e Azul Bauhaus para barras históricas
    bar_colors = ["#eee41f" if i == len(y_values) - 1 else "#005eb8" for i in range(len(y_values))]

    fig = go.Figure(
        data=[
            go.Bar(
                x=x_labels,
                y=y_values,
                marker=dict(
                    color=bar_colors,
                    line=dict(color="#000000", width=1.5),
                ),
                text=[f"R$ {val:,.2f}" for val in y_values],
                textposition="auto",
                customdata=institutions,
                hovertemplate="<b>%{x}</b> (%{customdata})<br>Total: R$ %{y:,.2f}<extra></extra>",
            )
        ]
    )

    fig.update_layout(
        **BAUHAUS_LAYOUT,
        height=350,
        xaxis=dict(showgrid=False, linecolor="#262626", tickfont=dict(color="#d4d4d8")),
        yaxis=dict(showgrid=True, gridcolor="#1c1c20", tickprefix="R$ ", tickfont=dict(color="#d4d4d8")),
    )
    return fig


def render_projections_chart(projections: List[Dict[str, Any]]) -> go.Figure:
    """Gera um gráfico analítico Bauhaus com as projeções futuras de gastos por parcelamento."""
    if not projections:
        fig = go.Figure()
        fig.update_layout(
            **BAUHAUS_LAYOUT,
            annotations=[
                dict(
                    text="NENHUM PARCELAMENTO ATIVO PROJETADO",
                    x=0.5,
                    y=0.5,
                    showarrow=False,
                    font=dict(size=13, color="#a1a1aa"),
                )
            ],
        )
        return fig

    periods = [f"{p['month']:02d}/{p['year']}" for p in projections]
    totals = [p["total_projected"] for p in projections]
    items_count = [p["items_count"] for p in projections]

    fig = go.Figure()

    # Barras em Amarelo Bauhaus
    fig.add_trace(
        go.Bar(
            x=periods,
            y=totals,
            name="Gastos Contratados",
            marker=dict(
                color="#eee41f",
                line=dict(color="#000000", width=1.5),
            ),
            text=[f"R$ {v:,.2f}" for v in totals],
            textposition="auto",
            textfont=dict(color="#000000"),
            customdata=items_count,
            hovertemplate="<b>%{x}</b><br>Comprometido: R$ %{y:,.2f}<br>Compras parceladas ativas: %{customdata}<extra></extra>",
        )
    )

    # Linha de tendência em Vermelho Bauhaus com marcadores quadrados
    fig.add_trace(
        go.Scatter(
            x=periods,
            y=totals,
            mode="lines+markers",
            name="Curva de Quitação",
            line=dict(color="#e1251b", width=3, shape="spline", smoothing=1.0), 
            marker=dict(size=9, color="#e1251b", symbol="square", line=dict(color="#000000", width=1)),
            hoverinfo="skip",
        )
    )

    fig.update_layout(
        **BAUHAUS_LAYOUT,
        height=380,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.2,
            xanchor="center",
            x=0.5,
            font=dict(color="#f5f5f0"),
        ),
        xaxis=dict(showgrid=False, linecolor="#262626", tickfont=dict(color="#d4d4d8")),
        yaxis=dict(showgrid=True, gridcolor="#1c1c20", tickprefix="R$ ", tickfont=dict(color="#d4d4d8")),
    )
    return fig
