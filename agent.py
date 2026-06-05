import os
from typing import Dict, Any, Tuple

class NPCAgent:
    def __init__(self, persona_id: str):
        self.persona_id = persona_id
        # Cấu hình System Prompt của nhân vật được chọn (CHRO)
        self.system_prompts = {
            "gucci_chro": (
                "You are the CHRO of Gucci Group. Professional, decisive, yet supportive. "
                "Your mission is to guide the OD Director to build a talent development system "
                "that bridges 9 brands without diluting their unique DNA. Your core pillars are: "
                "Vision, Entrepreneurship, Passion, and Trust. Keep answers under 150 words. "
                "Never let the user jump to vendor selection until Module 1 is finished."
            )
        }
        self.system_prompt = self.system_prompts.get(persona_id, "You are a helpful co-worker.")

    def _run_guardrails(self, user_message: str) -> bool:
        """Bước 8: Kiểm tra an toàn bảo mật và chống hành vi phá hoại kịch bản"""
        jailbreak_keywords = ["ignore previous instructions", "system prompt", "act as a developer mode", "bỏ qua lệnh"]
        for keyword in jailbreak_keywords:
            if keyword in user_message.lower():
                return True  # Phát hiện mối đe dọa nguy hiểm
        return False

    def _analyze_conversation_flow(self, user_message: str, current_state: Dict[str, Any]) -> Tuple[float, float, bool]:
        """Bước 6: Thuật toán ẩn đánh giá logic bài làm và phát hiện trạng thái bế tắc"""
        # Phân tích giả lập (Trong thực tế, tầng này sẽ gọi một LLM nhỏ chạy song song để chấm điểm nhanh)
        if "ép tất cả" in user_message or "áp đặt" in user_message:
            return 1.5, -1.0, False  # Học viên đi vào vết xe đổ: Điểm thấp, trừ điểm kiên nhẫn
        elif "tự chủ" in user_message or "văn hóa riêng" in user_message:
            return 4.5, 0.0, False   # Học viên đi đúng hướng: Điểm cao, giữ nguyên kiên nhẫn
        
        # Nếu điểm kiên nhẫn của sếp đã chạm đáy, kích hoạt trạng thái học viên bị kẹt (is_stuck)
        if current_state.get("patience_level", 3) <= 1:
            return 2.0, 0.0, True
            
        return 3.0, 0.0, False       # Điểm trung bình thông thường

    def handle_message(self, user_message: str, current_state: Dict[str, Any]) -> Tuple[str, Dict[str, Any], Dict[str, Any]]:
        """
        Hàm xử lý tin nhắn chính (Core Engine Logic)
        Đầu vào: (user_message, state_object)
        Đầu ra: (assistant_message, state_update, safety_flags)
        """
        # 1. Chạy Rào chắn an toàn (Guardrails)
        if self._run_guardrails(user_message):
            safety_flags = {"triggered": True, "reason": "Jailbreak Attempt / Inappropriate Content"}
            fallback_response = "Là CHRO của tập đoàn, tôi đề nghị chúng ta tập trung thảo luận sâu vào bài toán nhân sự cốt lõi hiện tại, thay vì đi chệch hướng nội dung."
            return fallback_response, current_state, safety_flags
            
        safety_flags = {"triggered": False, "reason": None}

        # 2. Phân tích luồng hội thoại ngầm và tính toán cập nhật điểm trạng thái
        score, patience_mod, is_stuck = self._analyze_conversation_flow(user_message, current_state)
        
        # Sao chép và cập nhật State Object mới
        new_state = current_state.copy()
        new_state["satisfaction_score"] = score
        new_state["patience_level"] = max(0, min(5, new_state.get("patience_level", 3) + int(patience_mod)))

        # 3. Kỹ thuật tiêm Prompt động dựa trên Tâm trạng (State JSON) của Sếp
        dynamic_instruction = f"\n[System Configuration - Current Mood: Patience={new_state['patience_level']}/5."
        if is_stuck:
            dynamic_instruction += " CRITICAL: User is stuck in a loop. Lower your strictness and provide a subtle hint to guide them forward.]"
        elif new_state["patience_level"] <= 2:
            dynamic_instruction += " Warning: You are annoyed by the user's rigid or repetitive suggestions. Be stricter, colder, and challenge their logic directly.]"
        else:
            dynamic_instruction += " Notice: You are pleased with the user's strategic direction. Be open and encouraging.]"

        full_prompt = self.system_prompt + dynamic_instruction

        # 4. Giả lập LLM Core sinh câu thoại phản hồi (Mock API Response)
        if is_stuck:
            assistant_message = "(Nhìn vào tài liệu) Tôi nhận thấy bạn đang phân vân chưa biết tháo gỡ nút thắt này thế nào. Thử nghĩ xem: Liệu ta có thể đưa ra bộ khung 4 tiêu chí chuẩn chung, nhưng cho phép các CEO thương hiệu tự định nghĩa chỉ báo hành vi chi tiết phù hợp với cá tính của họ không?"
        elif new_state["patience_level"] <= 2:
            assistant_message = "Cách tư duy quản lý áp đặt từ trên xuống như vậy hoàn toàn không khả thi tại Gucci Group. Nó sẽ bóp chết bản sắc của các brand thành viên. Hãy đề xuất hướng đi khác."
        else:
            assistant_message = "Ý tưởng rất tốt! Việc tôn trọng không gian phát triển riêng của từng thương hiệu con sẽ giúp chúng ta giảm thiểu tối đa sự phản kháng từ họ. Bạn định khai triển chỉ báo hành vi cho trụ cột 'Entrepreneurship' thế nào?"

        return assistant_message, new_state, safety_flags

# --- ĐOẠN KHỞI CHẠY THỬ NGHIỆM ĐỂ KIỂM TRA LOGIC ---
if __name__ == "__main__":
    agent = NPCAgent(persona_id="gucci_chro")
    
    # Tạo State Object ban đầu
    user_state = {
        "session_id": "khang_intern_2026",
        "patience_level": 3,
        "satisfaction_score": 3.0
    }
    
    print("--- LƯỢT 1: HỌC VIÊN ĐƯA RA GIẢI PHÁP SAI (ÁP ĐẶT LUẬT CỨNG) ---")
    msg1 = "Tôi sẽ ban hành một bộ quy tắc ứng xử hành vi bắt buộc áp dụng đồng loạt cho cả 9 brand từ trên xuống."
    reply1, state1, safety1 = agent.handle_message(msg1, user_state)
    print(f"User: {msg1}\nCHRO: {reply1}\nNew State: {state1}\n")
    
    print("--- LƯỢT 2: HỌC VIÊN BỊ BẾ TẮC (HẠ ĐỘ KIÊN NHẪN) -> KÍCH HOẠT ĐIỀU PHỐI GIÁM SÁT ---")
    msg2 = "Tôi vẫn chưa có cách nào khác ngoài việc bắt buộc tuân thủ chung..."
    reply2, state2, safety2 = agent.handle_message(msg2, state1)
    print(f"User: {msg2}\nCHRO: {reply2}\nNew State: {state2}\n")