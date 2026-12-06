from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Recategorizar Fatura", page_icon="◆", layout="wide")

# Aplica CSS Bauhaus
css_path = Path(__file__).parent.parent / "assets" / "styles.css"
if css_path.exists():
    with open(css_path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

from src.core.database import SessionLocal
from src.models.category import Category
from src.models.institution import Institution
from src.models.invoice import Invoice
from src.services.auth_service import AuthService
from src.services.categorizer import CategorizerService
from src.ui.metrics import (
    render_bauhaus_header,
    render_info_banner,
    render_kpi_card,
    render_section_title,
)

st.session_state.setdefault("recat_editor_ver", 0)
st.session_state.setdefault("recat_feedback", None)

db = SessionLocal()
try:
    user = AuthService.get_or_create_default_user(db)
    user_id = user.id

    render_bauhaus_header(
        index_label="05 // RECLASSIFICAÇÃO DE FATURA",
        title="Recategorizar Fatura",
        subtitle="Revise lançamentos, reaplique regras automáticas ou reclassifique em lote uma fatura já carregada.",
        shape="diamond",
        color="blue",
    )

    feedback = st.session_state.get("recat_feedback")
    if feedback:
        level, msg = feedback
        if level == "success":
            st.success(msg)
        else:
            st.info(msg)
        st.session_state["recat_feedback"] = None

    invoices = (
        db.query(Invoice)
        .filter(Invoice.user_id == user_id)
        .order_by(Invoice.reference_year.desc(), Invoice.reference_month.desc())
        .all()
    )

    if not invoices:
        render_info_banner(
            "<strong>Nenhuma fatura carregada encontrada.</strong><br>"
            "Acesse <b>Faturas &amp; Upload</b> para importar seu primeiro arquivo PDF antes de recategorizar.",
            "warning",
        )
        st.stop()

    institutions = db.query(Institution).order_by(Institution.name.asc()).all()
    inst_options = {"all": "Todas as Instituições"}
    for inst in institutions:
        inst_options[inst.slug] = inst.name

    col_sel1, col_sel2 = st.columns([1, 2])
    with col_sel1:
        selected_inst_slug = st.selectbox(
            "Instituição emissora",
            options=list(inst_options.keys()),
            format_func=lambda x: inst_options[x],
            key="recat_inst_filter",
        )

    filtered_invoices = (
        invoices
        if selected_inst_slug == "all"
        else [inv for inv in invoices if inv.institution.slug == selected_inst_slug]
    )

    if not filtered_invoices:
        st.warning(f"Nenhuma fatura encontrada para {inst_options[selected_inst_slug]}.")
        st.stop()

    inv_labels = {
        inv.id: (
            f"{inv.institution.name} • {inv.reference_month:02d}/{inv.reference_year} "
            f"(R$ {inv.total_amount:,.2f} • {len(inv.items)} itens)"
        )
        for inv in filtered_invoices
    }

    with col_sel2:
        selected_invoice_id = st.selectbox(
            "Fatura carregada",
            options=list(inv_labels.keys()),
            format_func=lambda x: inv_labels[x],
            key="recat_invoice_select",
        )

    selected_invoice = next(inv for inv in filtered_invoices if inv.id == selected_invoice_id)
    invoice_items = sorted(selected_invoice.items, key=lambda x: x.purchase_date, reverse=True)

    categories = db.query(Category).order_by(Category.name.asc()).all()
    cat_names = [c.name for c in categories]
    cat_id_by_name = {c.name: c.id for c in categories}
    cat_name_by_id = {c.id: c.name for c in categories}

    others_count = sum(
        1 for item in invoice_items if (item.category.name if item.category else "Outros") == "Outros"
    )
    distinct_cats = len({item.category_id for item in invoice_items})
    others_pct = (others_count / len(invoice_items) * 100) if invoice_items else 0.0

    col_k1, col_k2, col_k3, col_k4 = st.columns(4)
    with col_k1:
        render_kpi_card(
            "Total da Fatura",
            f"R$ {selected_invoice.total_amount:,.2f}",
            f"Ref. {selected_invoice.reference_month:02d}/{selected_invoice.reference_year}",
            "neutral",
            shape="square",
        )
    with col_k2:
        render_kpi_card(
            "Lançamentos",
            f"{len(invoice_items)} itens",
            f"{selected_invoice.institution.name}",
            "neutral",
            shape="circle",
        )
    with col_k3:
        render_kpi_card(
            'Itens em "Outros"',
            f"{others_count} itens",
            f"{others_pct:.1f}% da fatura",
            "up" if others_count > 0 else "down",
            shape="triangle",
        )
    with col_k4:
        render_kpi_card(
            "Categorias Ativas",
            f"{distinct_cats} categorias",
            "Distribuídas nesta fatura",
            "neutral",
            shape="diamond",
        )

    st.markdown("---")

    # 1. Reaplicação automática com base nas regras atuais
    render_section_title("Reaplicar Regras Automáticas", shape="triangle", color="yellow")
    st.caption(
        "Reavalie os lançamentos já salvos usando suas regras personalizadas e o dicionário léxico atuais."
    )

    with st.container(horizontal=True):
        reapply_others = st.button(
            'Reaplicar regras apenas em "Outros"',
            key="btn_reapply_others",
            icon=":material/auto_fix_high:",
            type="secondary",
        )
        reapply_all = st.button(
            "Reaplicar regras em toda a fatura",
            key="btn_reapply_all",
            icon=":material/refresh:",
            type="secondary",
        )

    if reapply_others or reapply_all:
        result = CategorizerService.reapply_rules_to_invoice(
            db=db,
            user_id=user_id,
            invoice_id=selected_invoice.id,
            only_others=reapply_others,
        )
        st.session_state["recat_editor_ver"] += 1
        if result["updated"] > 0:
            st.session_state["recat_feedback"] = (
                "success",
                f"{result['updated']} de {result['total']} lançamento(s) atualizado(s) com base nas regras atuais.",
            )
        else:
            st.session_state["recat_feedback"] = (
                "info",
                "Nenhum lançamento mudou de categoria com as regras atuais.",
            )
        st.rerun()

    st.markdown("---")

    # 2. Filtros e revisão manual / em lote
    render_section_title("Revisar e Recategorizar Lançamentos", shape="square", color="blue")

    with st.container(horizontal=True, vertical_alignment="bottom"):
        search_term = st.text_input(
            "Buscar estabelecimento ou descrição",
            placeholder="Ex: IFOOD, UBER, FARMACIA...",
            key="recat_search",
        )
        selected_cats = st.multiselect(
            "Filtrar por categoria atual",
            options=cat_names,
            placeholder="Todas as categorias",
            key="recat_cat_filter",
        )
        only_others_filter = st.toggle(
            'Somente "Outros"',
            value=False,
            key="recat_only_others",
        )

    filtered_items = invoice_items
    if search_term.strip():
        needle = search_term.strip().upper()
        filtered_items = [item for item in filtered_items if needle in item.description.upper()]
    if only_others_filter:
        filtered_items = [
            item
            for item in filtered_items
            if (item.category.name if item.category else "Outros") == "Outros"
        ]
    elif selected_cats:
        selected_cat_set = set(selected_cats)
        filtered_items = [
            item
            for item in filtered_items
            if (item.category.name if item.category else "Outros") in selected_cat_set
        ]

    if not filtered_items:
        st.info("Nenhum lançamento corresponde aos filtros aplicados.")
    else:
        st.caption(f"Exibindo {len(filtered_items)} de {len(invoice_items)} lançamento(s).")

        with st.expander(
            f"Aplicar categoria em massa aos {len(filtered_items)} itens filtrados",
            icon=":material/checklist:",
        ):
            with st.form("recat_bulk_assign_form", border=False):
                col_b1, col_b2 = st.columns([2, 1], vertical_alignment="bottom")
                with col_b1:
                    bulk_cat_id = st.selectbox(
                        "Nova categoria para os itens filtrados",
                        options=list(cat_name_by_id.keys()),
                        format_func=lambda cid: cat_name_by_id[cid],
                        key="recat_bulk_cat",
                    )
                with col_b2:
                    bulk_memorize = st.checkbox(
                        "Memorizar regras futuras",
                        value=True,
                        key="recat_bulk_memorize",
                    )
                bulk_submit = st.form_submit_button(
                    f"Aplicar aos {len(filtered_items)} itens filtrados",
                    type="secondary",
                    icon=":material/done_all:",
                )

            if bulk_submit:
                updates = [
                    {"item_id": item.id, "new_category_id": bulk_cat_id}
                    for item in filtered_items
                ]
                updated = CategorizerService.bulk_reclassify_items(
                    db=db,
                    user_id=user_id,
                    updates=updates,
                    apply_to_future=bulk_memorize,
                )
                st.session_state["recat_editor_ver"] += 1
                if updated > 0:
                    st.session_state["recat_feedback"] = (
                        "success",
                        f"{updated} lançamento(s) atualizado(s) para '{cat_name_by_id[bulk_cat_id]}'.",
                    )
                else:
                    st.session_state["recat_feedback"] = (
                        "info",
                        "Todos os itens filtrados já pertenciam a essa categoria.",
                    )
                st.rerun()

        df_items = pd.DataFrame(
            {
                "Data": [item.purchase_date.strftime("%d/%m/%Y") for item in filtered_items],
                "Descrição": [item.description for item in filtered_items],
                "Categoria": [item.category.name if item.category else "Outros" for item in filtered_items],
                "Parcela": [
                    f"{item.current_installment:02d}/{item.total_installments:02d}"
                    if item.total_installments > 1
                    else "À vista"
                    for item in filtered_items
                ],
                "Valor (R$)": [round(float(item.amount), 2) for item in filtered_items],
            },
            index=pd.Index([item.id for item in filtered_items], name="item_id"),
        )

        column_config = {
            "Data": st.column_config.TextColumn("Data da Compra", width="small"),
            "Descrição": st.column_config.TextColumn("Estabelecimento / Descrição", width="large"),
            "Categoria": st.column_config.SelectboxColumn(
                "Categoria",
                options=cat_names,
                required=True,
                width="medium",
            ),
            "Parcela": st.column_config.TextColumn("Parcela", width="small"),
            "Valor (R$)": st.column_config.NumberColumn(
                "Valor (R$)",
                format="R$ %.2f",
                width="small",
            ),
        }

        editor_key = f"recat_editor_{selected_invoice.id}_{st.session_state['recat_editor_ver']}"

        with st.form("recat_batch_form", border=False):
            edited_df = st.data_editor(
                df_items,
                column_config=column_config,
                disabled=["Data", "Descrição", "Parcela", "Valor (R$)"],
                hide_index=True,
                width="stretch",
                alt="Tabela editável de lançamentos da fatura para recategorização em lote",
                key=editor_key,
            )

            with st.container(horizontal=True, vertical_alignment="center"):
                memorize_changes = st.checkbox(
                    "Memorizar alterações como regras para futuras faturas",
                    value=True,
                    key="recat_form_memorize",
                )
                save_submitted = st.form_submit_button(
                    "Salvar alterações",
                    type="primary",
                    icon=":material/save:",
                )

        if save_submitted:
            updates = []
            for item_id, new_cat_name in edited_df["Categoria"].items():
                if new_cat_name != df_items.at[item_id, "Categoria"]:
                    new_cat_id = cat_id_by_name.get(new_cat_name)
                    if new_cat_id:
                        updates.append({"item_id": str(item_id), "new_category_id": new_cat_id})

            if not updates:
                st.info("Nenhuma categoria foi alterada na tabela.")
            else:
                updated = CategorizerService.bulk_reclassify_items(
                    db=db,
                    user_id=user_id,
                    updates=updates,
                    apply_to_future=memorize_changes,
                )
                st.session_state["recat_editor_ver"] += 1
                suffix = " e regras memorizadas" if memorize_changes else ""
                st.session_state["recat_feedback"] = (
                    "success",
                    f"{updated} lançamento(s) recategorizado(s){suffix} com sucesso.",
                )
                st.rerun()

finally:
    db.close()
