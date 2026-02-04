import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# Configurações de layout
st.set_page_config(page_title="Grade Mestra Pro", layout="wide")

# Estilo para Visualização e Print
st.markdown("""
<style>
    @media print {
        .no-print, .stSidebar, .stTabs [data-baseweb="tab-list"], button { display: none !important; }
        .stTable { width: 100% !important; border: 1px solid black !important; }
    }
    .stTable { background-color: white !important; color: black !important; width: 100%; border-collapse: collapse; }
    td { white-space: pre-wrap !important; font-size: 13px !important; text-align: center !important; border: 1px solid #ddd !important; padding: 6px !important; color: black !important; }
    th { background-color: #f0f2f6 !important; color: black !important; border: 1px solid #ddd !important; }
</style>
""", unsafe_allow_html=True)

st.title("📚 Grade Mestra Pro")
nome_escola = st.text_input("🏢 Nome da Escola", "Minha Escola Municipal")

# --- MEMÓRIA ---
if 'h_salas' not in st.session_state: st.session_state['h_salas'] = []
if 'h_profs' not in st.session_state: st.session_state['h_profs'] = []

# --- LÓGICA DE HORÁRIO TOTALMENTE FLEXÍVEL ---
def calcular_grade_flexivel(inicio, dur_aula, h_rec, dur_rec):
    blocos = []
    # h_at assume o horário de início EXATO (mesmo que quebrado, ex: 07:07)
    h_at = datetime.combine(datetime.today(), inicio)
    h_rec_ini = datetime.combine(datetime.today(), h_rec)
    h_rec_fim = h_rec_ini + timedelta(minutes=dur_rec)

    for i in range(1, 6):
        fim_previsto = h_at + timedelta(minutes=dur_aula)
        
        # Se a aula é cortada pelo recreio (horário quebrado no meio ou início)
        if h_at < h_rec_ini and fim_previsto > h_rec_ini:
            # Parte A
            blocos.append(f"{i}ª Aula (A): {h_at.strftime('%H:%M')}-{h_rec_ini.strftime('%H:%M')}")
            # Recreio
            blocos.append(f"☕ RECREIO: {h_rec_ini.strftime('%H:%M')}-{h_rec_fim.strftime('%H:%M')}")
            # Parte B (calcula o resto do tempo da aula)
            minutos_restantes = (fim_previsto - h_rec_ini).seconds // 60
            fim_b = h_rec_fim + timedelta(minutes=minutos_restantes)
            blocos.append(f"{i}ª Aula (B): {h_rec_fim.strftime('%H:%M')}-{fim_b.strftime('%H:%M')}")
            h_at = fim_b
        else:
            # Pula o recreio se o horário atual estiver dentro dele
            if h_at >= h_rec_ini and h_at < h_rec_fim:
                h_at = h_rec_fim
            
            # Se o recreio for exatamente entre duas aulas
            if h_at == h_rec_ini:
                blocos.append(f"☕ RECREIO: {h_rec_ini.strftime('%H:%M')}-{h_rec_fim.strftime('%H:%M')}")
                h_at = h_rec_fim
                
            ini_s = h_at.strftime("%H:%M")
            h_at += timedelta(minutes=dur_aula)
            blocos.append(f"{i}ª Aula: {ini_s}-{h_at.strftime('%H:%M')}")
            
    return blocos

def cor_celula(val):
    if "☕" in val: return 'background-color: #E0E0E0; font-weight: bold;'
    if "VAGA" in val or val == " ": return 'color: #CCC;'
    if "|" in val:
        sala = val.split("|")[0]
        cores = ['#CCE5FF', '#D4EDDA', '#FFF3CD', '#FADCE9', '#E2E3E5', '#D1ECF1']
        idx = sum(ord(c) for c in sala) % len(cores)
        return f'background-color: {cores[idx]}; color: black; font-weight: bold; border: 1px solid #888;'
    return ''

# --- ABAS E TURNOS ---
abas = st.tabs(["🌅 MATUTINO", "☀️ VESPERTINO", "🌙 NOTURNO"])
config_turnos = [("Matutino", "07:30", abas[0]), ("Vespertino", "13:15", abas[1]), ("Noturno", "18:30", abas[2])]

for nome, h_padrao, aba in config_turnos:
    with aba:
        with st.sidebar:
            st.header(f"⚙️ {nome}")
            # h_i agora aceita qualquer minuto digitado ou selecionado
            h_i = st.time_input(f"Início exato {nome}", datetime.strptime(h_padrao, "%H:%M"), key=f"hi_{nome}")
            d_a = st.number_input(f"Duração Aula (min)", 15, 120, 45, key=f"da_{nome}")
            h_r = st.time_input(f"Início Recreio {nome}", datetime.strptime("09:15" if "Mat" in nome else "15:15", "%H:%M"), key=f"hr_{nome}")
            d_r = st.number_input(f"Duração Recreio", 5, 60, 20, key=f"dr_{nome}")

        lista_h = calcular_grade_flexivel(h_i, d_a, h_r, d_r)
        
        st.subheader(f"📝 Grade {nome}")
        cols = st.columns(5)
        dias = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta"]
        grade_final = {"Horário": lista_h}

        for idx, dia in enumerate(dias):
            with cols[idx]:
                st.markdown(f"**{dia}**")
                if st.button(f"Limpar {dia}", key=f"L_{nome}_{dia}"):
                    for h in lista_h: 
                        if f"s_{nome}_{dia}_{h}" in st.session_state: st.session_state[f"s_{nome}_{dia}_{h}"] = ""

                col_dados = []
                for h in lista_h:
                    if "☕" in h:
                        col_dados.append("☕ INTERVALO")
                    else:
                        with st.expander(f"⌚ {h}"):
                            tipo = st.radio("Tipo", ["Aula", "Vaga"], key=f"t_{nome}_{dia}_{h}", horizontal=True)
                            if tipo == "Aula":
                                s_s = st.selectbox("Sala Salva", [""] + sorted(list(set(st.session_state['h_salas']))), key=f"ss_{nome}_{dia}_{h}")
                                s_t = st.text_input("Nova Sala", key=f"s_{nome}_{dia}_{h}")
                                sala_f = s_s if s_s != "" else s_t
                                p_s = st.selectbox("Prof Salva", [""] + sorted(list(set(st.session_state['h_profs']))), key=f"ps_{nome}_{dia}_{h}")
                                p_t = st.text_input("Nova Prof", key=f"p_{nome}_{dia}_{h}")
                                prof_f = p_s if p_s != "" else p_t
                                if s_t and s_t not in st.session_state['h_salas']: st.session_state['h_salas'].append(s_t)
                                if p_t and p_t not in st.session_state['h_profs']: st.session_state['h_profs'].append(p_t)
                                col_dados.append(f"{sala_f}|{prof_f}" if sala_f else " ")
                            else:
                                col_dados.append("AULA VAGA")
                grade_final[dia] = col_dados

        if st.button(f"🚀 GERAR TABELA {nome.upper()}", key=f"G_{nome}"):
            st.markdown(f"<div style='background-color:white; padding:15px; border:2px solid black;'><h2 style='text-align:center; color:black;'>{nome_escola}</h2><h3 style='text-align:center; color:black;'>Turno {nome}</h3>", unsafe_allow_html=True)
            df = pd.DataFrame(grade_final)
            df_v = df.copy()
            for d in dias: df_v[d] = df_v[d].apply(lambda x: x.replace("|", "\n") if "|" in x else x)
            st.table(df_v.style.applymap(cor_celula))
            st.markdown("</div>", unsafe_allow_html=True)
            st.markdown('<button onclick="window.print()" style="width:100%; padding:15px; margin-top:10px; background-color:#28a745; color:white; border-radius:8px; font-weight:bold; cursor:pointer;">📸 CLIQUE PARA SALVAR/PRINTAR</button>', unsafe_allow_html=True)
      
