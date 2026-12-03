import html
import streamlit as st

_SHAPE_CLASS = {
    "circle": "bh-circle",
    "square": "bh-square",
    "triangle": "bh-triangle",
    "diamond": "bh-diamond",
}

_COLOR_CLASS = {
    "yellow": "bh-yellow",
    "red": "bh-red",
    "blue": "bh-blue",
    "white": "bh-white",
    "black": "bh-black",
}


def shape_html(shape: str = "square", color: str = "yellow") -> str:
    """Retorna HTML de uma forma geométrica Bauhaus (sem uso de emojis)."""
    s_cls = _SHAPE_CLASS.get(shape, "bh-square")
    c_cls = _COLOR_CLASS.get(color, "bh-yellow")
    return f'<span class="bh-shape {s_cls} {c_cls}" aria-hidden="true"></span>'


def render_bauhaus_header(
    index_label: str,
    title: str,
    subtitle: str,
    shape: str = "trio",
    color: str = "yellow",
):
    """Renderiza cabeçalho arquitetônico Bauhaus com formas geométricas e link para a tela inicial."""
    if shape == "trio":
        emblem = (
            f"{shape_html('circle', 'yellow')}"
            f"{shape_html('triangle', 'red')}"
            f"{shape_html('square', 'blue')}"
        )
    else:
        emblem = shape_html(shape, color)

    header_html = f"""
    <div class="bauhaus-page-header">
        <div>
            <div class="bauhaus-page-eyebrow">
                {emblem}
                <span>{html.escape(index_label)}</span>
            </div>
            <h1 class="bauhaus-page-title">{html.escape(title)}</h1>
            <p class="bauhaus-page-sub">{html.escape(subtitle)}</p>
        </div>
        <a href="/" target="_self" class="bauhaus-nav-back">
            <span>←</span>
            <span>Início</span>
        </a>
    </div>
    """
    st.html(header_html)


def render_section_title(title: str, shape: str = "square", color: str = "yellow"):
    """Renderiza título de seção com marcador geométrico Bauhaus."""
    section_html = f"""
    <div class="bauhaus-section-title">
        {shape_html(shape, color)}
        <span>{html.escape(title)}</span>
    </div>
    """
    st.html(section_html)


def render_kpi_card(
    title: str,
    value: str,
    subtext: str = "",
    trend: str = "neutral",
    shape: str = "square",
):
    """
    Renderiza um card KPI estilizado no padrão Bauhaus (cantos retos e marcador geométrico).
    trend pode ser: 'up', 'down', 'neutral'
    """
    trend_class = f"kpi-{trend}" if trend in ["up", "down", "neutral"] else "kpi-neutral"
    shape_color = "red" if trend == "up" else ("blue" if trend == "neutral" else "yellow")

    sub_html = f'<div class="kpi-subtext {trend_class}">{html.escape(subtext)}</div>' if subtext else ""
    card_html = f"""
    <div class="kpi-card">
        <div>
            <div class="kpi-header-row">
                <span class="kpi-title">{html.escape(title)}</span>
                {shape_html(shape, shape_color)}
            </div>
            <div class="kpi-value">{html.escape(value)}</div>
        </div>
        {sub_html}
    </div>
    """
    st.html(card_html)


def render_info_banner(message: str, box_type: str = "info"):
    """Renderiza uma caixa de aviso estilizada ('info', 'success', 'warning') com forma geométrica."""
    shape_map = {
        "info": ("circle", "blue"),
        "success": ("square", "yellow"),
        "warning": ("triangle", "yellow"),
    }
    shape, color = shape_map.get(box_type, ("circle", "blue"))
    banner_html = f"""
    <div class="{box_type}-box">
        {shape_html(shape, color)}
        <div>{message}</div>
    </div>
    """
    st.html(banner_html)
