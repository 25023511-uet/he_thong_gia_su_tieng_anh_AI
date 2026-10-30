"""
English Tutor AI - Entry Point
Intelligent English Tutor System using Hybrid AI (Knowledge Graph A* + LLM)
"""
import streamlit as st

def main():
    st.set_page_config(
        page_title="Hệ thống Gia sư Tiếng Anh Thông minh",
        page_icon="🎓",
        layout="wide"
    )
    st.title("🎓 Hệ thống Gia sư Luyện thi Tiếng Anh Thông minh")
    st.info("Hệ thống đang được khởi tạo theo mô hình phân tầng Modular Layered Architecture.")

if __name__ == "__main__":
    main()
