with open("data/app_orange_connected.py", "r", encoding="utf-8") as f:
    text = f.read()

# 1. Add alias if not present
if "save_invoice_record = save_invoice_to_history" not in text:
    target = "def history_to_csv_bytes"
    replacement = "save_invoice_record = save_invoice_to_history\n\n\ndef history_to_csv_bytes"
    text = text.replace(target, replacement, 1)

# 2. Find start of section 11
sec11_marker = "# 11. MAIN STREAMLIT INTERFACE\n# ========================================================="
idx = text.find(sec11_marker)
if idx != -1:
    header = text[:idx + len(sec11_marker)]
    body = text[idx + len(sec11_marker):].strip()
    
    # Check if already in main()
    if not body.startswith("def main():"):
        indented_lines = ["    st.set_page_config(\n        page_title=\"Invoice Intelligence\",\n        page_icon=\"📄\",\n        layout=\"wide\",\n    )"]
        for line in body.splitlines():
            if line.strip():
                indented_lines.append("    " + line)
            else:
                indented_lines.append("")
        
        main_body = "\n".join(indented_lines)
        new_text = header + "\n\ndef main():\n" + main_body + "\n\n\nif __name__ == \"__main__\":\n    main()\n"
        with open("data/app_orange_connected.py", "w", encoding="utf-8") as f:
            f.write(new_text)
        print("Updated app_orange_connected.py with main() successfully!")
    else:
        print("Already has main()")
else:
    print("Section 11 marker not found!")

