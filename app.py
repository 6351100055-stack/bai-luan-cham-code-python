import streamlit as st
import json
import ast
import pandas as pd
import plotly.express as px
from openai import OpenAI
import re

# ==========================================
# CẤU HÌNH GIAO DIỆN & API
# ==========================================
st.set_page_config(page_title="Chấm điểm Code Python", page_icon="📝", layout="wide")

# DÁN API KEY GROQ CỦA BẠN VÀO ĐÂY
GROQ_API_KEY = st.secrets["GROQ_API_KEY"]

# Khởi tạo Client
client_local = OpenAI(base_url="http://127.0.0.1:1234/v1", api_key="lm-studio")
client_cloud = OpenAI(base_url="https://api.groq.com/openai/v1", api_key=GROQ_API_KEY)

# ==========================================
# CÁC HÀM XỬ LÝ
# ==========================================
def kiem_tra_cu_phap(code_str):
    try:
        ast.parse(code_str)
        return True, "Hợp lệ"
    except SyntaxError as e:
        return False, f"Lỗi cú pháp tại dòng {e.lineno}: {e.msg}"

def trich_xuat_json(text):
    try:
        text = text.replace("```json", "").replace("```", "").strip()
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
    except:
        pass
    return {"diem": 0, "nhan_xet": "AI trả lời sai định dạng."}

try:
    with open('data_mau.json', 'r', encoding='utf-8') as f:
        data_mau = json.load(f)
except FileNotFoundError:
    st.error("⛔ Không tìm thấy file data_mau.json!")
    st.stop()

# ==========================================
# GIAO DIỆN CHÍNH
# ==========================================
st.title("📝 Hệ thống Chấm điểm Code Python (AI Local & Cloud)")
st.info("**Đề bài:** Viết hàm tính Mô-men uốn (M = q*L²/8) và Lực cắt (Q = q*L/2) cho dầm đơn giản. "
        "Thông số: L = 7.5m, q = 20 kN/m. **Kết quả đúng:** M = 140.625, Q = 75.0.")

st.divider()

# Sidebar cấu hình
st.sidebar.header("⚙️ Cấu hình Nâng cao")
temp_local = st.sidebar.slider("Temperature (AI Local - Qwen3)", 0.1, 1.0, 0.1, 0.1, help="Nhiệt độ càng thấp, AI càng ổn định.")
temp_cloud = st.sidebar.slider("Temperature (AI Cloud - Groq)", 0.1, 1.0, 0.1, 0.1)

st.subheader("1. Chọn bài làm của sinh viên")
col_chon, col_diem = st.columns([3, 1])

with col_chon:
    # Thêm mô tả cho từng bài để dễ test
    bai_chon = st.selectbox(
        "Chọn ID bài làm (Từ 1 đến 20):", 
        options=[item['id'] for item in data_mau],
        help="Các bài ID 11, 12, 13 cố tình viết sai cú pháp để test tính năng chặn lỗi."
    )

code_cua_sv = next(item['code'] for item in data_mau if item['id'] == bai_chon)
diem_chuan = next(item['diem_chuan'] for item in data_mau if item['id'] == bai_chon)

with col_diem:
    st.metric("Điểm do Con người chấm (Chuẩn)", f"{diem_chuan} / 10")

st.code(code_cua_sv, language='python')

if st.button("🚀 Bắt đầu chấm điểm bằng AI", type="primary", use_container_width=True):
    is_valid, msg = kiem_tra_cu_phap(code_cua_sv)
    
    # --- XỬ LÝ LỖI CÚ PHÁP THÂN THIỆN ---
    if not is_valid:
        st.warning(f"⚠️ **Hệ thống đã chặn gửi tới AI!** Bài làm của sinh viên mắc lỗi cú pháp Python. Theo quy chế, bài này nhận 0 điểm.")
        st.error(f"Chi tiết lỗi: {msg}")
    else:
        st.success("✅ Code hợp lệ cú pháp. Đang tiến hành gửi cho 2 mô hình AI chấm điểm...")
        
        prompt = f"""
        Bạn là giảng viên chấm bài Python. Chấm điểm đoạn code sau (thang 10).
        Đề bài: Tính M = q*L^2/8 và Q = q*L/2 với L=7.5, q=20. Kết quả đúng M=140.625, Q=75.
        Code sinh viên: \n{code_cua_sv}\n
        Trả về DUY NHẤT định dạng JSON: {{"diem": 8.5, "nhan_xet": "..."}}
        """
        
        col1, col2 = st.columns(2)
        
        # --- CỘT LOCAL ---
        with col1:
            st.markdown("### 🤖 AI Local (Qwen3 4B)")
            with st.spinner('Local đang suy nghĩ...'):
                try:
                    res = client_local.chat.completions.create(
                        model="qwen3-4b-2507",
                        messages=[{"role": "user", "content": prompt}],
                        temperature=temp_local
                    )
                    data_ai = trich_xuat_json(res.choices[0].message.content)
                    
                    # Hiển thị đẹp mắt
                    st.metric(label="Điểm AI Local chấm", value=f"{data_ai.get('diem', 0)} / 10", 
                              delta=f"{data_ai.get('diem', 0) - diem_chuan} so với chuẩn", delta_color="inverse")
                    st.info(f"**Nhận xét:** {data_ai.get('nhan_xet', 'Không có')}")
                except Exception as e:
                    st.error(f"Lỗi kết nối Local: {e}")

        # --- CỘT CLOUD ---
        with col2:
            st.markdown("### ☁️ AI Cloud (Groq OSS 120B)")
            with st.spinner('Cloud đang suy nghĩ...'):
                try:
                    res = client_cloud.chat.completions.create(
                        model="openai/gpt-oss-120b",
                        messages=[{"role": "user", "content": prompt}],
                        temperature=temp_cloud
                    )
                    data_ai = trich_xuat_json(res.choices[0].message.content)
                    
                    # Hiển thị đẹp mắt
                    st.metric(label="Điểm AI Cloud chấm", value=f"{data_ai.get('diem', 0)} / 10",
                              delta=f"{data_ai.get('diem', 0) - diem_chuan} so với chuẩn", delta_color="inverse")
                    st.success(f"**Nhận xét:** {data_ai.get('nhan_xet', 'Không có')}")
                except Exception as e:
                    st.error(f"Lỗi kết nối Cloud: {e}")

# ==========================================
# PHẦN KHẢO SÁT VÀ XUẤT CSV
# ==========================================
st.divider()
st.header("2. Báo cáo Khảo sát 20 trường hợp")
st.write("Dưới đây là bảng tổng hợp kết quả chấm của AI so với Điểm chuẩn (Dữ liệu mô phỏng để làm báo cáo).")

if 'df_demo' not in st.session_state:
    st.session_state['df_demo'] = pd.DataFrame({
        "ID_Bai": range(1, 21),
        "Diem_Chuan": [x['diem_chuan'] for x in data_mau],
        "Diem_Local": [10, 9, 8, 10, 9, 3, 5, 2, 9, 4, 0, 0, 0, 8, 3, 10, 10, 10, 7, 9],
        "Diem_Cloud": [10, 10, 9, 10, 10, 4, 6, 3, 9, 5, 0, 0, 0, 9, 4, 10, 10, 10, 8, 9]
    })

df = st.session_state['df_demo']
st.dataframe(df, use_container_width=True, hide_index=True)

# Vẽ biểu đồ
fig = px.bar(df, x="ID_Bai", y=["Diem_Chuan", "Diem_Local", "Diem_Cloud"], 
             barmode="group", 
             title="Biểu đồ so sánh độ chính xác: Con người vs AI Local vs AI Cloud",
             labels={"value": "Điểm số", "variable": "Nguồn chấm", "ID_Bai": "Mã bài tập"})
st.plotly_chart(fig, use_container_width=True)

# Nút xuất file
csv = df.to_csv(index=False).encode('utf-8')
st.download_button(
    label="📥 Tải xuống Báo cáo (CSV)",
    data=csv,
    file_name='bao_cao_cham_diem.csv',
    mime='text/csv',
)