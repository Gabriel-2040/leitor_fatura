import html
from pathlib import Path
import streamlit as st

# Configuração da página principal (Tela Inicial Bauhaus)
st.set_page_config(
    page_title="Inteligência Financeira - Início",
    page_icon="■",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Carrega CSS global (Bauhaus System)
css_path = Path(__file__).parent / "assets" / "styles.css"
if css_path.exists():
    with open(css_path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

from src.core.database import SessionLocal
from src.core.seed import seed_database
from src.services.auth_service import AuthService
from src.services.analytics import AnalyticsService
from src.services.projections import ProjectionService

# Garante que o banco e sementes estão carregados
if "db_initialized" not in st.session_state:
    seed_database()
    st.session_state["db_initialized"] = True

# Inicializa sessão do usuário
db = SessionLocal()
try:
    user = AuthService.get_or_create_default_user(db)
    st.session_state["user_id"] = user.id
    st.session_state["user_name"] = user.name
    st.session_state["user_email"] = user.email
finally:
    db.close()

# Sidebar de Perfil
with st.sidebar:
    st.markdown("### **Fintech BI**")
    st.markdown(f"**Usuário:** {st.session_state.get('user_name', 'Usuário Pessoal')}")
    st.caption(f"Armazenamento 100% Local • `{st.session_state.get('user_email')}`")
    st.markdown("---")
    st.caption("Navegue pelos blocos amarelos na tela inicial ou pelo menu lateral.")

# Carrega métricas consolidadas para os blocos da Tela Inicial
db = SessionLocal()
try:
    data = AnalyticsService.get_dashboard_data(db, st.session_state["user_id"])
    proj = ProjectionService.calculate_future_projections(db, st.session_state["user_id"], months_ahead=6)
finally:
    db.close()

if data["has_data"]:
    inv = data["target_invoice"]
    kpi = data["kpis"]
    diff = kpi["percentage_change"]
    fatura_val = f"R$ {inv['total_amount']:,.2f}"
    fatura_sub = f"{inv['institution_name']} • {inv['period']}"
    var_val = f"{diff:+.1f}%"
    var_sub = "vs mês anterior"
    if kpi["top_category"]:
        top = kpi["top_category"]
        top_val = f"R$ {top['amount']:,.2f}"
        top_sub = f"{top['name']} ({top['percentage']:.1f}%)"
    else:
        top_val = "R$ 0,00"
        top_sub = "Sem categoria"
else:
    fatura_val = "R$ 0,00"
    fatura_sub = "Nenhuma fatura importada"
    var_val = "0,0%"
    var_sub = "Sem histórico"
    top_val = "R$ 0,00"
    top_sub = "Aguardando faturas"

tot_comm = proj["total_committed"]
active_commitments = sum(p["items_count"] for p in proj["projections"])
proj_val = f"R$ {tot_comm:,.2f}"
proj_sub = f"{active_commitments} parcelas futuras ativas"

safe_user = html.escape(str(st.session_state.get("user_name", "Usuário Pessoal")))
safe_fatura_sub = html.escape(fatura_sub)
safe_top_sub = html.escape(top_sub)

bauhaus_home_html = f"""
<div class="bauhaus-topbar">
    <div class="bauhaus-brand">
        <span class="bauhaus-brand-mark"></span>
        <span>FINTECH BI // INTELIGÊNCIA FINANCEIRA</span>
    </div>
    <div class="bauhaus-meta">USO LOCAL • {safe_user.upper()}</div>
</div>

<div class="bauhaus-grid">
    <!-- Retângulo Maior (2/3 da tela) -->
    <div class="bauhaus-card bauhaus-card-main">
        <div>
            <div class="bauhaus-card-header">
                <span class="bauhaus-index">01 / PAINEL PRINCIPAL</span>
                <div class="bauhaus-shapes" aria-hidden="true">
                    <span class="shape-circle"></span>
                    <span class="shape-triangle"></span>
                    <span class="shape-square"></span>
                </div>
            </div>
            <h1 class="bauhaus-main-title">Inteligência<br>Financeira Pessoal</h1>
            <p class="bauhaus-main-desc">
                Transforme faturas de cartão de crédito em PDF (Nubank, Itaú, Bradesco e Caixa)
                em análise BI executiva, categorização contínua e previsão exata de parcelas futuras.
            </p>
        </div>

        <div>
            <div class="bauhaus-metrics-row">
                <div>
                    <div class="bauhaus-metric-label">Fatura Recente</div>
                    <div class="bauhaus-metric-value">{fatura_val}</div>
                    <div class="bauhaus-metric-sub">{safe_fatura_sub}</div>
                </div>
                <div>
                    <div class="bauhaus-metric-label">Variação Mensal</div>
                    <div class="bauhaus-metric-value">{var_val}</div>
                    <div class="bauhaus-metric-sub">{var_sub}</div>
                </div>
                <div>
                    <div class="bauhaus-metric-label">Maior Impacto</div>
                    <div class="bauhaus-metric-value">{top_val}</div>
                    <div class="bauhaus-metric-sub">{safe_top_sub}</div>
                </div>
            </div>

            <div class="bauhaus-links-bar">
                <a href="/Dashboard_BI" target="_self" class="bauhaus-link bauhaus-link-primary">
                    Abrir Dashboard BI <span>→</span>
                </a>
                <a href="/Faturas_e_Upload" target="_self" class="bauhaus-link">
                    Importar PDF →
                </a>
                <a href="/Projecoes_Futuras" target="_self" class="bauhaus-link">
                    Ver Projeções →
                </a>
            </div>
        </div>
    </div>

    <!-- Coluna Direita (1/3 da tela): 3 Retângulos Menores -->
    <div class="bauhaus-side-stack">
        <div class="bauhaus-card bauhaus-card-mini">
            <div>
                <div class="bauhaus-card-header">
                    <span class="bauhaus-index">02 / IMPORTAÇÃO</span>
                    <span class="shape-circle" aria-hidden="true"></span>
                </div>
                <h2 class="bauhaus-mini-title">Faturas &amp; Upload</h2>
                <p class="bauhaus-mini-desc">
                    Envie PDFs do Nubank, Itaú, Bradesco ou Caixa para extração automática.
                </p>
            </div>
            <div class="bauhaus-links-bar">
                <a href="/Faturas_e_Upload" target="_self" class="bauhaus-link">
                    Importar fatura PDF →
                </a>
                <a href="/Recategorizar_Fatura" target="_self" class="bauhaus-link">
                    Recategorizar fatura →
                </a>
            </div>
        </div>

        <div class="bauhaus-card bauhaus-card-mini">
            <div>
                <div class="bauhaus-card-header">
                    <span class="bauhaus-index">03 / PREVISÃO</span>
                    <span class="shape-triangle" aria-hidden="true"></span>
                </div>
                <h2 class="bauhaus-mini-title">Projeções Futuras</h2>
                <p class="bauhaus-mini-desc">
                    <strong>{proj_val}</strong> comprometidos • {proj_sub}.
                </p>
            </div>
            <div class="bauhaus-links-bar">
                <a href="/Projecoes_Futuras" target="_self" class="bauhaus-link">
                    Ver curva de parcelas →
                </a>
            </div>
        </div>

        <div class="bauhaus-card bauhaus-card-mini">
            <div>
                <div class="bauhaus-card-header">
                    <span class="bauhaus-index">04 / REFORÇO</span>
                    <span class="shape-square" aria-hidden="true"></span>
                </div>
                <h2 class="bauhaus-mini-title">Categorias &amp; Regras</h2>
                <p class="bauhaus-mini-desc">
                    Gerencie macrocategorias e regras aprendidas automaticamente.
                </p>
            </div>
            <div class="bauhaus-links-bar">
                <a href="/Categorias_e_Regras" target="_self" class="bauhaus-link">
                    Gerenciar regras →
                </a>
            </div>
        </div>
    </div>
</div>
"""

st.html(bauhaus_home_html)
