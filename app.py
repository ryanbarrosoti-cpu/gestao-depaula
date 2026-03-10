import streamlit as st
import pandas as pd
import plotly.express as px
import os

st.set_page_config(page_title="Gestão De Paula", layout="wide")

URL = "https://docs.google.com/spreadsheets/d/1fKCMVLg7b8Wn9fU02Rmmz75Vnz_umDecYj-cv9ceAXw/export?format=csv&gid=1421929865"

@st.cache_data(ttl=2)
def carregar_dados():
    df = pd.read_csv(URL, dtype=str)
    def limpar_financeiro(v):
        if pd.isna(v) or str(v).strip() == "" or "nan" in str(v).lower(): return 0.0
        s = str(v).replace('R$', '').replace(' ', '').replace('\xa0', '').replace('.', '').replace(',', '.').strip()
        try: return float(s)
        except: return 0.0
    
    # --- MAPEAMENTO DAS COLUNAS ---
    df['Cliente'] = df.iloc[:, 0].fillna("NÃO INFORMADO").str.strip().str.upper() 
    df['Servico_Limpo'] = df.iloc[:, 1].fillna("").str.strip().str.upper() 
    df['Data_Original'] = df.iloc[:, 2].fillna("") 
    df['Valor_Bruto'] = df.iloc[:, 3].apply(limpar_financeiro) 
    df['Telefone'] = df.iloc[:, 5].fillna("NÃO INFORMADO") # COLUNA F
    df['Tecnico'] = df.iloc[:, 6].fillna("").str.strip().str.upper() 
    df['Pecas'] = df.iloc[:, 7].apply(limpar_financeiro) 
    df['Status'] = df.iloc[:, 9].fillna("").str.strip().str.upper() 
    
    df['N_Lucro'] = df['Valor_Bruto'] - df['Pecas']
    
    # Datas para os gráficos
    df['Data_Ref'] = pd.to_datetime(df.iloc[:, 2], dayfirst=True, errors='coerce')
    df['Ano_Str'] = df['Data_Ref'].dt.year.fillna(0).astype(int).astype(str)
    df['Mes_Num'] = df['Data_Ref'].dt.month.fillna(0).astype(int)
    meses_pt = {1: 'JAN', 2: 'FEV', 3: 'MAR', 4: 'ABR', 5: 'MAI', 6: 'JUN', 7: 'JUL', 8: 'AGO', 9: 'SET', 10: 'OUT', 11: 'NOV', 12: 'DEZ', 0: 'N/A'}
    df['Mes_Ano'] = df['Mes_Num'].map(meses_pt) + "/" + df['Ano_Str'].str[-2:]
    
    return df

def real(n):
    return f"R$ {n:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')

try:
    df_base = carregar_dados()

    # --- CABEÇALHO ---
    col_logo, col_tit = st.columns([1, 6]) 
    with col_logo:
        nome_logo = "de_paula_silva_logo_dark.png"
        if os.path.exists(nome_logo): st.image(nome_logo, width=100)
    with col_tit:
        st.markdown("<h2 style='margin-bottom:0;'>De Paula Silva Refrigeração</h2>", unsafe_allow_html=True)
        st.caption("Controle Financeiro e Operacional")

    # --- ALERTA DE VENCIDOS ---
    df_vencidos_total = df_base[df_base['Status'] == "VENCIDO"]
    qtd_vencidos = len(df_vencidos_total)

    if 'mostrar_vencidos' not in st.session_state:
        st.session_state.mostrar_vencidos = False

    if qtd_vencidos > 0:
        with st.container():
            st.warning(f"⚠️ **Atenção Ryan:** Existem {qtd_vencidos} serviços VENCIDOS.")
            c_btn1, c_btn2, _ = st.columns([1, 1, 3])
            if c_btn1.button("✅ VER QUEM", use_container_width=True): st.session_state.mostrar_vencidos = True
            if c_btn2.button("❌ AGORA NÃO", use_container_width=True): st.session_state.mostrar_vencidos = False

            if st.session_state.mostrar_vencidos:
                tab_v = df_vencidos_total[['Cliente', 'Telefone', 'Servico_Limpo', 'Data_Original']]
                tab_v.columns = ['👤 CLIENTE', '📞 TELEFONE', '🛠️ SERVIÇO', '📅 DATA']
                st.dataframe(tab_v, use_container_width=True, hide_index=True)
                if st.button("⬆️ FECHAR TABELA", use_container_width=True):
                    st.session_state.mostrar_vencidos = False
                    st.rerun()
                st.write("---")

    # --- FILTROS ---
    st.write("")
    c1, c2, c3 = st.columns(3)
    with c1: sel_ano = st.selectbox("📅 Ano:", ["Todos"] + sorted(df_base[df_base['Ano_Str']!="0"]['Ano_Str'].unique(), reverse=True))
    df_f = df_base.copy() if sel_ano == "Todos" else df_base[df_base['Ano_Str'] == sel_ano].copy()
    with c2: sel_servico = st.selectbox("🛠️ Serviço:", ["Todos"] + sorted(df_f[df_f['Servico_Limpo']!=""]['Servico_Limpo'].unique()))
    if sel_servico != "Todos": df_f = df_f[df_f['Servico_Limpo'] == sel_servico]
    with c3: sel_tecnico = st.selectbox("👨‍🔧 Técnico:", ["Todos"] + sorted(df_f[df_f['Tecnico']!=""]['Tecnico'].unique()))
    df = df_f.copy() if sel_tecnico == "Todos" else df_f[df_f['Tecnico'] == sel_tecnico].copy()

    # --- MÉTRICAS ---
    fat, lucro = df['Valor_Bruto'].sum(), df['N_Lucro'].sum()
    atend = len(df[df['Servico_Limpo'] != ""])
    venc_f = len(df[df['Status'] == "VENCIDO"])

    m1, m2 = st.columns(2); m3, m4 = st.columns(2)
    m1.metric("Faturamento", real(fat)); m2.metric("Lucro Líquido", real(lucro))
    m3.metric("Atendimentos", atend); m4.metric("Vencidos (Filtro)", venc_f)

    st.divider()

    # --- GRÁFICOS LADO A LADO ---
    g1, g2 = st.columns(2)
    with g1:
        st.subheader("🏆 Ranking de Serviços")
        rank = df[df['Servico_Limpo']!=""]['Servico_Limpo'].value_counts().reset_index()
        rank.columns = ['Serviço', 'Qtd']
        fig1 = px.bar(rank, x='Qtd', y='Serviço', orientation='h', text='Qtd', color_continuous_scale='Blues')
        fig1.update_layout(height=400, margin=dict(l=100, r=20, t=20, b=20), plot_bgcolor='rgba(0,0,0,0)',
                          xaxis={'fixedrange': True, 'visible': False}, yaxis={'fixedrange': True, 'categoryorder':'total ascending', 'title': ''})
        fig1.update_traces(textfont_size=18, textposition='outside', cliponaxis=False)
        st.plotly_chart(fig1, use_container_width=True, config={'displayModeBar': False})

    with g2:
        st.subheader("👨‍🔧 Técnico Responsável")
        tec = df[df['Tecnico']!=""]['Tecnico'].value_counts().reset_index()
        tec.columns = ['Técnico', 'Atendimentos']
        fig2 = px.pie(tec, values='Atendimentos', names='Técnico', hole=0.5, color_discrete_sequence=['#003366', '#87CEEB'])
        fig2.update_traces(textinfo='label+value', textfont_size=14)
        fig2.update_layout(showlegend=False, height=400, margin=dict(t=20, b=20, l=20, r=20))
        st.plotly_chart(fig2, use_container_width=True, config={'displayModeBar': False})

    # --- EVOLUÇÃO MENSAL (OS GRÁFICOS QUE FALTAVAM) ---
    st.divider()
    st.subheader("📊 Evolução Mensal")
    df_t = df[(df['Data_Ref'].notna())].copy()
    if not df_t.empty:
        df_agrup = df_t.groupby(['Ano_Str', 'Mes_Num', 'Mes_Ano']).agg({'Valor_Bruto': 'sum', 'N_Lucro': 'sum'}).reset_index().sort_values(['Ano_Str', 'Mes_Num'])
        c_g1, c_g2 = st.columns(2)
        
        with c_g1:
            st.markdown("<h4 style='text-align: center;'>Faturamento</h4>", unsafe_allow_html=True)
            fig_fat = px.bar(df_agrup, x='Mes_Ano', y='Valor_Bruto', text='Valor_Bruto', color_discrete_sequence=['#003366'])
            fig_fat.update_traces(texttemplate='%{text:,.2f}', textposition='outside')
            fig_fat.update_layout(height=350, xaxis={'fixedrange': True, 'title': ''}, 
                                 yaxis={'fixedrange': True, 'visible': False, 'range': [0, df_agrup['Valor_Bruto'].max() * 1.4]}, 
                                 margin=dict(t=20, b=20), separators=',.')
            st.plotly_chart(fig_fat, use_container_width=True, config={'displayModeBar': False})
            
        with c_g2:
            st.markdown("<h4 style='text-align: center;'>Valor Líquido</h4>", unsafe_allow_html=True)
            fig_luc = px.bar(df_agrup, x='Mes_Ano', y='N_Lucro', text='N_Lucro', color_discrete_sequence=['#87CEEB'])
            fig_luc.update_traces(texttemplate='%{text:,.2f}', textposition='outside')
            fig_luc.update_layout(height=350, xaxis={'fixedrange': True, 'title': ''}, 
                                 yaxis={'fixedrange': True, 'visible': False, 'range': [0, df_agrup['N_Lucro'].max() * 1.4]}, 
                                 margin=dict(t=20, b=20), separators=',.')
            st.plotly_chart(fig_luc, use_container_width=True, config={'displayModeBar': False})

except Exception as e:
    st.error(f"Erro: {e}")