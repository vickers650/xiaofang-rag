# 文书生成核心模块
import os
from datetime import datetime
from docx import Document as DocxDocument
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from langchain_openai import ChatOpenAI
import sys

# 引入 rag_engine
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rag_engine import FireRAGEngine


def set_font(run, font_name="仿宋", size=14, bold=False):
    run.font.name = font_name
    run.font.size = Pt(size)
    run.font.bold = bold
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)


def set_cell_text(cell, text, size=12, bold=False, align="left"):
    cell.text = ""
    p = cell.paragraphs[0]
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = Pt(20)
    run = p.add_run(text)
    set_font(run, size=size, bold=bold)


def add_paragraph(doc, text, align="left", indent=False, font_size=16, bold=False):
    p = doc.add_paragraph()
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "right":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if indent:
        p.paragraph_format.first_line_indent = Pt(font_size * 2)
    p.paragraph_format.line_spacing = Pt(28)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(text)
    set_font(run, size=font_size, bold=bold)
    return p


def get_llm():
    return ChatOpenAI(
        api_key=os.getenv("SILICONFLOW_API_KEY"),
        base_url=os.getenv("LLM_BASE_URL", "https://api.siliconflow.cn/v1"),
        model=os.getenv("LLM_MODEL_NAME", "deepseek-ai/DeepSeek-V3"),
        temperature=0.1,
    )


def generate_decision_doc(case_fact):
    """生成行政处罚决定书"""
    engine = FireRAGEngine()
    llm = get_llm()

    # 1. RAG 检索法条
    legal_basis, _ = engine.ask(f"根据以下违法行为，适用什么法条？{case_fact}")

    # 2. LLM 生成字段
    prompt = f"""你是一名消防执法文书撰写助手。根据以下信息生成《行政处罚决定书》字段。
案件事实：{case_fact}
法律依据：{legal_basis}
以 JSON 输出，字段：文书编号、当事人姓名、身份证号、地址、违法事实、证据、法律依据、处罚决定、履行方式和期限、复议机关、诉讼法院、执法机关
只输出 JSON。"""
    import json
    response = llm.invoke(prompt).content
    cleaned = response.replace("```json", "").replace("```", "").strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}") + 1
    data = json.loads(cleaned[start:end])

    # 3. 生成 Word
    doc = DocxDocument()
    section = doc.sections[0]
    section.top_margin = Cm(3.7)
    section.bottom_margin = Cm(3.5)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(2.6)

    add_paragraph(doc, "行政处罚决定书", align="center", font_size=22, bold=True)
    add_paragraph(doc, "", font_size=16)
    add_paragraph(doc, f"编号：{data.get('文书编号', '')}", align="right", font_size=16)
    add_paragraph(doc, "", font_size=16)
    add_paragraph(doc, f"当事人：{data.get('当事人姓名', '')}", font_size=16)
    add_paragraph(doc, f"身份证件号码：{data.get('身份证号', '')}", font_size=16)
    add_paragraph(doc, f"地址：{data.get('地址', '')}", font_size=16)
    add_paragraph(doc, "", font_size=16)
    add_paragraph(doc, f"现查明，{data.get('违法事实', '')}。", indent=True, font_size=16)
    add_paragraph(doc, "", font_size=16)
    add_paragraph(doc, f"以上事实主要证据如下：{data.get('证据', '')}。", indent=True, font_size=16)
    add_paragraph(doc, "", font_size=16)
    add_paragraph(doc, f"根据{data.get('法律依据', '')}的规定，决定对你（单位）作出如下行政处罚：", indent=True, font_size=16)
    add_paragraph(doc, data.get('处罚决定', ''), indent=True, font_size=16)
    add_paragraph(doc, "", font_size=16)
    add_paragraph(doc, f"履行方式和期限：{data.get('履行方式和期限', '')}", indent=True, font_size=16)
    add_paragraph(doc, f"如不服本决定，可自收到本决定书之日起六十日内向{data.get('复议机关', '')}申请行政复议，或者在六个月内依法向{data.get('诉讼法院', '')}提起行政诉讼。", indent=True, font_size=16)
    add_paragraph(doc, "", font_size=16)
    add_paragraph(doc, f"执法机关：{data.get('执法机关', '')}", align="right", font_size=16)
    add_paragraph(doc, f"日期：{datetime.now().strftime('%Y年%m月%d日')}", align="right", font_size=16)

    return doc


def generate_record_doc(case_fact):
    """生成询问笔录"""
    engine = FireRAGEngine()
    llm = get_llm()

    legal_basis, _ = engine.ask(f"根据以下违法行为，适用什么法条？{case_fact}")

    prompt = f"""你是一名消防执法人员。根据以下信息模拟询问笔录对话。
案件事实：{case_fact}
法律依据：{legal_basis}
生成 8-12 轮问答，以 JSON 输出，字段：询问时间、询问地点、询问人、记录人、被询问人、被询问人信息、对话（list of {{role, content}}）
只输出 JSON。"""
    import json
    response = llm.invoke(prompt).content
    cleaned = response.replace("```json", "").replace("```", "").strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}") + 1
    data = json.loads(cleaned[start:end])

    doc = DocxDocument()
    section = doc.sections[0]
    section.top_margin = Cm(3.7)
    section.bottom_margin = Cm(3.5)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(2.6)

    add_paragraph(doc, "询 问 笔 录", align="center", font_size=22, bold=True)
    add_paragraph(doc, "", font_size=16)
    add_paragraph(doc, f"询问时间：{data.get('询问时间', '')}", font_size=16)
    add_paragraph(doc, f"询问地点：{data.get('询问地点', '')}", font_size=16)
    add_paragraph(doc, f"询问人：{data.get('询问人', '')}    记录人：{data.get('记录人', '')}", font_size=16)
    add_paragraph(doc, f"被询问人：{data.get('被询问人', '')}", font_size=16)
    add_paragraph(doc, f"被询问人信息：{data.get('被询问人信息', '')}", font_size=16)
    add_paragraph(doc, "", font_size=16)

    for turn in data.get("对话", []):
        add_paragraph(doc, f"{turn['role']}：{turn['content']}", font_size=16)

    add_paragraph(doc, "", font_size=16)
    add_paragraph(doc, "被询问人签名：__________", align="right", font_size=16)
    add_paragraph(doc, f"日期：{datetime.now().strftime('%Y年%m月%d日')}", align="right", font_size=16)

    return doc


def generate_table_doc(case_fact):
    """生成立案审批表"""
    engine = FireRAGEngine()
    llm = get_llm()

    legal_basis, _ = engine.ask(f"根据以下违法行为，适用什么法条？{case_fact}")

    import json
    prompt = f"""根据以下信息生成《立案审批表》字段。
案件事实：{case_fact}
法律依据：{legal_basis}
以 JSON 输出，字段：案件来源、案件名称、当事人、法定代表人、案由、法律依据、承办人意见、审批意见
只输出 JSON。"""
    response = llm.invoke(prompt).content
    cleaned = response.replace("```json", "").replace("```", "").strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}") + 1
    data = json.loads(cleaned[start:end])

    doc = DocxDocument()
    section = doc.sections[0]
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("立 案 审 批 表")
    set_font(run, size=22, bold=True)
    doc.add_paragraph()

    table = doc.add_table(rows=6, cols=4)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    row = table.rows[0]
    set_cell_text(row.cells[0], "案件来源", bold=True, align="center")
    set_cell_text(row.cells[1], data.get("案件来源", ""))
    set_cell_text(row.cells[2], "案件名称", bold=True, align="center")
    set_cell_text(row.cells[3], data.get("案件名称", ""))

    row = table.rows[1]
    set_cell_text(row.cells[0], "当事人", bold=True, align="center")
    set_cell_text(row.cells[1], data.get("当事人", ""))
    set_cell_text(row.cells[2], "法定代表人", bold=True, align="center")
    set_cell_text(row.cells[3], data.get("法定代表人", ""))

    row = table.rows[2]
    set_cell_text(row.cells[0], "案由", bold=True, align="center")
    merged = row.cells[1].merge(row.cells[2]).merge(row.cells[3])
    set_cell_text(merged, data.get("案由", ""))

    row = table.rows[3]
    set_cell_text(row.cells[0], "法律依据", bold=True, align="center")
    merged = row.cells[1].merge(row.cells[2]).merge(row.cells[3])
    set_cell_text(merged, data.get("法律依据", ""))

    row = table.rows[4]
    set_cell_text(row.cells[0], "承办人意见", bold=True, align="center")
    merged = row.cells[1].merge(row.cells[2]).merge(row.cells[3])
    set_cell_text(merged, data.get("承办人意见", ""))

    row = table.rows[5]
    set_cell_text(row.cells[0], "承办人签名", bold=True, align="center")
    set_cell_text(row.cells[1], "")
    set_cell_text(row.cells[2], "日期", bold=True, align="center")
    set_cell_text(row.cells[3], datetime.now().strftime("%Y年%m月%d日"))

    return doc