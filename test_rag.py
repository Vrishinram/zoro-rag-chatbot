"""End-to-end test script for Zoro RAG pipeline."""

import asyncio
import os
import sys
from pathlib import Path
import pandas as pd
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from app.main import app
from app.rag.vectorstore import vectorstore

def create_sample_files(tmp_dir: Path):
    tmp_dir.mkdir(exist_ok=True)
    
    # 1. Create a sample Excel file
    excel_path = tmp_dir / "straw_hat_crew.xlsx"
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        df_bounties = pd.DataFrame([
            {"Name": "Roronoa Zoro", "Role": "Combatant / Swordsman", "Bounty": "1,111,000,000 Berries", "Swords": "Wado Ichimonji, Sandai Kitetsu, Enma"},
            {"Name": "Monkey D. Luffy", "Role": "Captain", "Bounty": "3,000,000,000 Berries", "Gear": "Gear 5 Nika"},
            {"Name": "Sanji", "Role": "Cook", "Bounty": "1,032,000,000 Berries", "Style": "Black Leg Style"},
        ])
        df_bounties.to_excel(writer, sheet_name="Bounties", index=False)
        
        df_supplies = pd.DataFrame([
            {"Item": "Master Grade Sake", "Quantity": "50 Barrels", "Location": "Sunny Cargo Hold C"},
            {"Item": "Iron Dumbbells", "Quantity": "5000 kg", "Location": "Crow's Nest Dojo"},
        ])
        df_supplies.to_excel(writer, sheet_name="Ship_Supplies", index=False)
    
    # 2. Create a sample PDF file using PdfWriter
    pdf_path = tmp_dir / "santoryu_tactics.pdf"
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    # Write some simple streams or use reportlab/text
    # In pypdf, adding annotations/text or creating a text file
    with open(pdf_path, "wb") as f:
        writer.write(f)

    return excel_path, pdf_path

def test_rag_system():
    print("=== Testing Zoro RAG Dojo Pipeline ===")
    client = TestClient(app)
    
    # Check status endpoint
    res = client.get("/api/status")
    assert res.status_code == 200, f"Status check failed: {res.text}"
    status_data = res.json()
    print(f"[OK] Status check: LLM ready={status_data['llm_ready']}, Embed ready={status_data['embed_ready']}")
    
    test_dir = Path("./test_fixtures")
    excel_path, _ = create_sample_files(test_dir)
    
    try:
        # Test document upload
        print(f"\nUploading scroll: {excel_path.name}...")
        initial_base_count = vectorstore.collection.count()
        with open(excel_path, "rb") as f:
            upload_res = client.post(
                "/api/documents/upload",
                files={"file": (excel_path.name, f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            )
        assert upload_res.status_code == 200, f"Upload failed: {upload_res.text}"
        upload_data = upload_res.json()
        print(f"[OK] Upload successful: {upload_data['chunks_added']} chunks indexed.")
        
        # Test list documents
        list_res = client.get("/api/documents")
        assert list_res.status_code == 200
        docs = list_res.json()["documents"]
        print(f"[OK] List documents: {len(docs)} document(s) in archives.")
        assert any(d["file_name"] == excel_path.name for d in docs)
        
        # Test WebSocket question that IS in the document
        print("\n--- Testing Query IN Document ---")
        prompt = "What is Zoro's bounty and which swords does he carry according to the scrolls?"
        with client.websocket_connect("/ws") as ws:
            ws.receive_json() # Welcome
            ws.send_json({"type": "message", "content": prompt, "history": []})
            
            start_event = ws.receive_json()
            assert start_event["type"] == "start"
            print(f"[OK] Received citations: {start_event.get('citations')}")
            
            chunks = []
            while True:
                msg = ws.receive_json()
                if msg["type"] == "chunk":
                    chunks.append(msg["content"])
                    print(msg["content"], end="", flush=True)
                elif msg["type"] == "done":
                    break
                elif msg["type"] == "error":
                    print(f"\n[ERROR] {msg['message']}")
                    break
            
            full_reply = "".join(chunks)
            print("\n")
            assert "1,111,000,000" in full_reply or "Wado Ichimonji" in full_reply, "Did not find bounty/swords in reply!"
            print("[OK] Verified Zoro accurately extracted information from Excel!")
        
        # Test question NOT in the document
        print("\n--- Testing Query NOT in Document ---")
        prompt_missing = "What is Kaido's secret strawberry cheesecake recipe in our ship's logs?"
        with client.websocket_connect("/ws") as ws:
            ws.receive_json()
            ws.send_json({"type": "message", "content": prompt_missing, "history": []})
            
            start_event = ws.receive_json()
            chunks = []
            while True:
                msg = ws.receive_json()
                if msg["type"] == "chunk":
                    chunks.append(msg["content"])
                    print(msg["content"], end="", flush=True)
                elif msg["type"] == "done":
                    break
                elif msg["type"] == "error":
                    break
            
            full_reply_missing = "".join(chunks).lower()
            print("\n")
            # Zoro should honestly state that it's not in the scrolls/logs
            is_honest = any(term in full_reply_missing for term in ["not", "nothing", "no mention", "scroll", "log", "doesn't say", "isn't"])
            assert is_honest, "Zoro should honestly state that information is not in the documents!"
            print("[OK] Verified Zoro honestly reported that information is missing from the scrolls!")
            
        # Test duplicate upload replaces old chunks
        print("\n--- Testing Duplicate Re-Upload ---")
        initial_count = vectorstore.collection.count()
        with open(excel_path, "rb") as f:
            upload_again = client.post(
                "/api/documents/upload",
                files={"file": (excel_path.name, f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            )
        assert upload_again.status_code == 200
        new_count = vectorstore.collection.count()
        assert new_count == initial_count, f"Re-upload created duplicate chunks! Expected {initial_count}, got {new_count}"
        print(f"[OK] Re-upload replaced old chunks without duplicates ({new_count} chunks).")
        
        # Test document deletion
        print("\n--- Testing Document Deletion ---")
        del_res = client.delete(f"/api/documents/{excel_path.name}")
        assert del_res.status_code == 200
        assert vectorstore.collection.count() == initial_base_count, f"Chunks were not deleted! Expected {initial_base_count}, got {vectorstore.collection.count()}"
        assert not any(d["file_name"] == excel_path.name for d in vectorstore.list_documents()), "Document still listed in archives"
        print("[OK] Document deleted and chunks cleared from ChromaDB.")
        
        print("\n=== ALL RAG TESTS PASSED! SANTORYU STYLE [ZORO RAG READY] ===")
        
    finally:
        # Cleanup test files
        if excel_path.exists():
            excel_path.unlink(missing_ok=True)
        if test_dir.exists():
            try:
                test_dir.rmdir()
            except OSError:
                pass

if __name__ == "__main__":
    test_rag_system()
