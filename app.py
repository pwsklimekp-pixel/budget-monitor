from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.calculations import (
    add_calculated_columns,
    combine_with_total,
    format_currency,
    format_pct,
    monthly_summary,
    styled_display_frame,
)
from utils.charts import build_budget_comparison_chart, build_difference_chart
from utils.db import (
    delete_record,
    fetch_records,
    init_db,
    insert_record,
    update_record,
    upsert_demo_data_if_empty,
)
from utils.storage import dataframe_to_excel_bytes


st.set_page_config(
    page_title="Monitor Budżetu Sprzedaży i Produkcji",
    page_icon="📊",
    layout="wide",
)

MONTHS = [
    "Styczeń",
    "Luty",
    "Marzec",
    "Kwiecień",
    "Maj",
    "Czerwiec",
    "Lipiec",
    "Sierpień",
    "Wrzesień",
    "Październik",
    "Listopad",
    "Grudzień",
]

DEFAULT_CATEGORIES = ["OSŁONY", "Stolarka", "Stolarka PWS", "zakupowe"]


@st.cache_data(show_spinner=False)
def load_data_cache(version: int) -> pd.DataFrame:
    del version
    df = fetch_records()
    return add_calculated_columns(df)


def refresh_data() -> None:
    st.session_state["data_version"] = st.session_state.get("data_version", 0) + 1
    st.cache_data.clear()


def kpi_status(delta: float) -> str:
    if delta > 0:
        return "✅"
    if delta < 0:
        return "🔴"
    return "🟡"


def initialize_app() -> None:
    init_db()
    upsert_demo_data_if_empty()
    if "data_version" not in st.session_state:
        st.session_state["data_version"] = 0


def render_sidebar_form(df_raw: pd.DataFrame) -> None:
    st.sidebar.header("➕ Dodaj rekord")

    with st.sidebar.form("add_record_form", clear_on_submit=True):
        month = st.selectbox("Miesiąc", MONTHS, index=2)
        category_options = sorted(set(DEFAULT_CATEGORIES + df_raw["Kategoria"].dropna().astype(str).tolist()))
        category = st.selectbox("Kategoria", category_options)

        budgeting_month = st.number_input("Miesiąc budżetowania (PLN)", min_value=0.0, value=0.0, step=1000.0)
        budget_assumed = st.number_input("Budżet Założony (PLN)", min_value=0.0, value=0.0, step=1000.0)
        budget_achieved = st.number_input("Budżet Osiągnięty (PLN)", min_value=0.0, value=0.0, step=1000.0)
        sales_plan = st.number_input("Plan Handlu (PLN)", min_value=0.0, value=0.0, step=1000.0)
        sales_achieved = st.number_input("Wykonanie Handlu (PLN)", min_value=0.0, value=0.0, step=1000.0)
        production_achieved = st.number_input("Wykonanie Produkcji (PLN)", min_value=0.0, value=0.0, step=1000.0)

        submitted = st.form_submit_button("Zapisz rekord", use_container_width=True)

        if submitted:
            insert_record(
                month=month,
                category=category,
                budgeting_month=budgeting_month,
                budget_assumed=budget_assumed,
                budget_achieved=budget_achieved,
                sales_plan=sales_plan,
                sales_achieved=sales_achieved,
                production_achieved=production_achieved,
            )
            refresh_data()
            st.sidebar.success("Rekord został zapisany.")


def render_filters(df_raw: pd.DataFrame) -> pd.DataFrame:
    st.subheader("Filtry")
    col1, col2 = st.columns([1, 1])

    with col1:
        month_options = ["Wszystkie"] + sorted(df_raw["Miesiąc"].dropna().unique().tolist(), key=lambda x: MONTHS.index(x) if x in MONTHS else 999)
        selected_month = st.selectbox("Wybierz miesiąc", month_options, index=0)

    with col2:
        category_options = ["Wszystkie"] + sorted(df_raw["Kategoria"].dropna().unique().tolist())
        selected_categories = st.multiselect(
            "Wybierz kategorie",
            category_options[1:],
            default=category_options[1:],
        )

    filtered = df_raw.copy()

    if selected_month != "Wszystkie":
        filtered = filtered[filtered["Miesiąc"] == selected_month]

    if selected_categories:
        filtered = filtered[filtered["Kategoria"].isin(selected_categories)]

    return filtered


def render_kpis(df: pd.DataFrame) -> None:
    summary = monthly_summary(df)
    st.subheader("Podsumowanie KPI")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Budżet Założony", format_currency(summary["Budżet Założony"]))
    c2.metric("Budżet Osiągnięty", format_currency(summary["Budżet Osiągnięty"]))
    c3.metric("Różnica", format_currency(summary["Różnica (PLN)"]), delta=format_pct(summary["Odchylenie (%)"]))
    c4.metric(
        "Produkcja / Handel",
        format_pct(summary["Realizacja handlu przez produkcję (%)"]),
        delta=kpi_status(summary["Różnica (PLN)"]),
    )

    c5, c6, c7 = st.columns(3)
    c5.metric("Plan Handlu", format_currency(summary["Plan Handlu"]))
    c6.metric("Wykonanie Handlu", format_currency(summary["Wykonanie Handlu"]))
    c7.metric("Wykonanie Produkcji", format_currency(summary["Wykonanie Produkcji"]))


def render_table_section(df: pd.DataFrame) -> None:
    st.subheader("Tabela danych")
    display_df = styled_display_frame(combine_with_total(df))
    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "id": st.column_config.NumberColumn("ID", disabled=True),
            "Miesiąc budżetowania": st.column_config.NumberColumn(format="%.2f"),
            "Budżet Założony": st.column_config.NumberColumn(format="%.2f"),
            "Budżet Osiągnięty": st.column_config.NumberColumn(format="%.2f"),
            "Różnica (PLN)": st.column_config.NumberColumn(format="%.2f"),
            "Odchylenie (%)": st.column_config.NumberColumn(format="%.2f"),
            "Plan Handlu": st.column_config.NumberColumn(format="%.2f"),
            "Wykonanie Handlu": st.column_config.NumberColumn(format="%.2f"),
            "Δ Osiągnięty vs Plan (PLN)": st.column_config.NumberColumn(format="%.2f"),
            "Δ Osiągnięty vs Plan (%)": st.column_config.NumberColumn(format="%.2f"),
            "Δ Handel vs Plan (PLN)": st.column_config.NumberColumn(format="%.2f"),
            "Δ Handel vs Plan (%)": st.column_config.NumberColumn(format="%.2f"),
            "Wykonanie Produkcji": st.column_config.NumberColumn(format="%.2f"),
            "Realizacja handlu przez produkcję (%)": st.column_config.NumberColumn(format="%.2f"),
        },
    )


def render_charts(df: pd.DataFrame) -> None:
    st.subheader("Wykresy")
    left, right = st.columns(2)
    chart_df = df.copy()

    with left:
        st.plotly_chart(build_budget_comparison_chart(chart_df), use_container_width=True)

    with right:
        st.plotly_chart(build_difference_chart(chart_df), use_container_width=True)


def render_export_section(df: pd.DataFrame) -> None:
    st.subheader("Eksport")
    summary = monthly_summary(df)
    export_df = styled_display_frame(combine_with_total(df))
    excel_bytes = dataframe_to_excel_bytes(export_df, summary)
    st.download_button(
        label="📥 Pobierz raport Excel",
        data=excel_bytes,
        file_name="raport_budzetu_sprzedazy_i_produkcji.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=False,
    )


def render_edit_delete_section(df_raw: pd.DataFrame) -> None:
    st.subheader("Edycja / usuwanie")

    if df_raw.empty:
        st.info("Brak danych do edycji.")
        return

    records_only = styled_display_frame(df_raw.copy())
    record_options = {
        f"ID {int(row['id'])} | {row['Miesiąc']} | {row['Kategoria']}": int(row["id"])
        for _, row in records_only.iterrows()
    }

    selected_label = st.selectbox("Wybierz rekord", list(record_options.keys()))
    selected_id = record_options[selected_label]
    selected_row = records_only[records_only["id"] == selected_id].iloc[0]

    with st.form("edit_record_form"):
        month = st.selectbox(
            "Miesiąc",
            MONTHS,
            index=MONTHS.index(selected_row["Miesiąc"]) if selected_row["Miesiąc"] in MONTHS else 0,
            key="edit_month",
        )
        category = st.text_input("Kategoria", value=str(selected_row["Kategoria"]))
        budgeting_month = st.number_input("Miesiąc budżetowania (PLN)", min_value=0.0, value=float(selected_row["Miesiąc budżetowania"]))
        budget_assumed = st.number_input("Budżet Założony (PLN)", min_value=0.0, value=float(selected_row["Budżet Założony"]))
        budget_achieved = st.number_input("Budżet Osiągnięty (PLN)", min_value=0.0, value=float(selected_row["Budżet Osiągnięty"]))
        sales_plan = st.number_input("Plan Handlu (PLN)", min_value=0.0, value=float(selected_row["Plan Handlu"]))
        sales_achieved = st.number_input("Wykonanie Handlu (PLN)", min_value=0.0, value=float(selected_row["Wykonanie Handlu"]))
        production_achieved = st.number_input("Wykonanie Produkcji (PLN)", min_value=0.0, value=float(selected_row["Wykonanie Produkcji"]))

        col_a, col_b = st.columns(2)
        save_clicked = col_a.form_submit_button("💾 Zapisz zmiany", use_container_width=True)
        delete_clicked = col_b.form_submit_button("🗑️ Usuń rekord", use_container_width=True)

        if save_clicked:
            update_record(
                record_id=selected_id,
                month=month,
                category=category,
                budgeting_month=budgeting_month,
                budget_assumed=budget_assumed,
                budget_achieved=budget_achieved,
                sales_plan=sales_plan,
                sales_achieved=sales_achieved,
                production_achieved=production_achieved,
            )
            refresh_data()
            st.success("Rekord został zaktualizowany.")

        if delete_clicked:
            delete_record(selected_id)
            refresh_data()
            st.warning("Rekord został usunięty.")


def main() -> None:
    initialize_app()

    st.title("📊 Monitor Budżetu Miesięcznego Sprzedaży i Produkcji")
    st.caption("Aplikacja webowa z zapisem do bazy danych SQLite oraz eksportem do Excel.")

    df_raw = load_data_cache(st.session_state["data_version"])
    render_sidebar_form(df_raw)

    filtered_df = render_filters(df_raw)

    if filtered_df.empty:
        st.warning("Brak danych dla wybranych filtrów.")
        return

    render_kpis(filtered_df)
    render_table_section(filtered_df)
    render_charts(filtered_df)
    render_export_section(filtered_df)
    render_edit_delete_section(df_raw)

    with st.expander("Jak liczone są wskaźniki?"):
        st.markdown(
            """
            - **Różnica (PLN)** = Budżet Osiągnięty - Budżet Założony  
            - **Odchylenie (%)** = Różnica / Budżet Założony × 100  
            - **Δ Handel vs Plan (PLN)** = Wykonanie Handlu - Plan Handlu  
            - **Δ Handel vs Plan (%)** = Δ Handel vs Plan / Plan Handlu × 100  
            - **Realizacja handlu przez produkcję (%)** = Wykonanie Produkcji / Wykonanie Handlu × 100  
            """
        )


if __name__ == "__main__":
    main()
