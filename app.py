import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

st.set_page_config(page_title="Sistema PCP", layout="wide")

st.title("🏭 Sistema PCP – Planejamento de Matéria Prima")

arquivo = st.file_uploader("Upload da planilha MP", type=["xlsx"])

if arquivo:

    df = pd.read_excel(arquivo, sheet_name="Base", header=1)
    df.columns = df.columns.str.strip().str.lower()

    # =============================
    # CONVERSÕES
    # =============================

    num_cols = [
        "espessura",
        "largura",
        "mp disp.",
        "forecast de mp mês",
        "forecast de mp mês +1",
        "forecast de mp mês +2"
    ]

    for c in num_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # =============================
    # FILTROS
    # =============================

    st.sidebar.header("Filtros")

    cliente = "Todos"
    familia = "Todas"

    if "cliente" in df.columns:
        cliente = st.sidebar.selectbox(
            "Cliente",
            ["Todos"] + sorted(df["cliente"].dropna().unique().tolist())
        )

    if "desc. família de mp" in df.columns:
        familia = st.sidebar.selectbox(
            "Família",
            ["Todas"] + sorted(df["desc. família de mp"].dropna().unique().tolist())
        )

    df_filt = df.copy()

    if cliente != "Todos":
        df_filt = df_filt[df_filt["cliente"] == cliente]

    if familia != "Todas":
        df_filt = df_filt[df_filt["desc. família de mp"] == familia]

    abas = st.tabs([
        "📊 Dashboard",
        "📦 Estoque",
        "📈 Planejamento",
        "📊 Curva ABC",
        "📋 Base de Dados"
    ])

    # =============================
    # DASHBOARD
    # =============================

    with abas[0]:

        total_mp = df_filt["mp disp."].sum()
        forecast = df_filt["forecast de mp mês"].sum()

        cobertura = total_mp / forecast if forecast > 0 else 0

        col1, col2, col3 = st.columns(3)

        col1.metric("MP disponível (ton)", round(total_mp,2))
        col2.metric("Forecast do mês", round(forecast,2))
        col3.metric("Cobertura de estoque", f"{round(cobertura,2)} meses")

        if cobertura < 1:
            st.error("⚠️ RISCO DE RUPTURA DE ESTOQUE")

        elif cobertura < 1.5:
            st.warning("⚠️ Estoque baixo")

        else:
            st.success("✅ Estoque saudável")

        # MP por cliente
        if "cliente" in df_filt.columns:

            mp_cli = df_filt.groupby("cliente")["mp disp."].sum().reset_index()

            fig = px.bar(
                mp_cli.sort_values("mp disp.", ascending=False),
                x="cliente",
                y="mp disp.",
                title="MP Disponível por Cliente"
            )

            st.plotly_chart(fig, use_container_width=True)

    # =============================
    # ESTOQUE
    # =============================

    with abas[1]:

        if "desc. família de mp" in df_filt.columns:

            mp_fam = df_filt.groupby("desc. família de mp")["mp disp."].sum().reset_index()

            fig = px.bar(
                mp_fam.sort_values("mp disp.", ascending=False),
                x="desc. família de mp",
                y="mp disp.",
                title="MP por Família"
            )

            st.plotly_chart(fig, use_container_width=True)

        if "tipo revestimento" in df_filt.columns:

            mp_rev = df_filt.groupby("tipo revestimento")["mp disp."].sum().reset_index()

            fig = px.bar(
                mp_rev,
                x="tipo revestimento",
                y="mp disp.",
                title="MP por Revestimento"
            )

            st.plotly_chart(fig, use_container_width=True)

        if "espessura" in df_filt.columns and "largura" in df_filt.columns:

            fig = px.density_heatmap(
                df_filt,
                x="largura",
                y="espessura",
                z="mp disp.",
                title="Distribuição de MP por Espessura x Largura"
            )

            st.plotly_chart(fig, use_container_width=True)

    # =============================
    # PLANEJAMENTO
    # =============================

    with abas[2]:

        consumo_mensal = df_filt["forecast de mp mês"].sum()

        consumo_dia = consumo_mensal / 30 if consumo_mensal > 0 else 0

        estoque = df_filt["mp disp."].sum()

        dias_cobertura = estoque / consumo_dia if consumo_dia > 0 else 0

        st.metric("Dias de cobertura", round(dias_cobertura,1))

        dias = np.arange(0,60)

        estoque_proj = estoque - consumo_dia * dias

        proj = pd.DataFrame({
            "dia": dias,
            "estoque": estoque_proj
        })

        fig = px.line(
            proj,
            x="dia",
            y="estoque",
            title="Projeção de Estoque (60 dias)"
        )

        st.plotly_chart(fig, use_container_width=True)

    # =============================
    # CURVA ABC
    # =============================

    with abas[3]:

        if "artigo" in df_filt.columns:

            df_abc = df_filt.groupby("artigo")["mp disp."].sum().reset_index()

            df_abc = df_abc.sort_values("mp disp.", ascending=False)

            df_abc["%"] = df_abc["mp disp."] / df_abc["mp disp."].sum() * 100
            df_abc["% acumulado"] = df_abc["%"].cumsum()

            def classe(v):

                if v <= 80:
                    return "A"
                elif v <= 95:
                    return "B"
                else:
                    return "C"

            df_abc["classe"] = df_abc["% acumulado"].apply(classe)

            fig = px.bar(
                df_abc,
                x="artigo",
                y="mp disp.",
                color="classe",
                title="Curva ABC de Matéria Prima"
            )

            st.plotly_chart(fig, use_container_width=True)

    # =============================
    # BASE
    # =============================

    with abas[4]:

        st.dataframe(df_filt)

        st.download_button(
            "Baixar dados filtrados",
            df_filt.to_csv(index=False),
            file_name="base_filtrada.csv"
        )