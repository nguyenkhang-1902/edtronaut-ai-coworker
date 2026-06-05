import os
from typing import Dict, Any, List, Tuple
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from dotenv import load_dotenv
load_dotenv()


class SessionState(BaseModel):
    session_id: str = Field(description="Định danh phiên học của học viên")
    current_module: str = Field(default="module_1", description="Module hiện tại học viên đang đứng")
    completed_goals: List[str] = Field(default_factory=list, description="Danh sách các mục tiêu đã hoàn thành")
    patience_level: int = Field(default=3, description="Độ kiên nhẫn của NPC (0-5)")
    satisfaction_score: float = Field(default=3.0, description="Điểm đánh giá lượt gần nhất (0.0-5.0)")
    is_stuck: bool = Field(default=False, description="Cờ hiệu học viên bị kẹt vòng lặp")
    
class AgentResponseSchema(BaseModel):
    current_module: str = Field(description="Module hiện tại học viên đang đứng (Ví dụ: 'module_1'). Chặn nhảy cóc kịch bản.")
    completed_goals: List[str] = Field(description="Danh sách các mục tiêu đã hoàn thành (Ví dụ: 'problem_statement', 'competency_v1').")
    patience_level: int = Field(description="Mức độ kiên nhẫn mới (0-5) dựa trên tính hợp tác của học viên.")
    satisfaction_score: float = Field(description="Điểm số đánh giá giải pháp (0.0-5.0) đối chiếu nghiêm ngặt theo Rubric.")
    score_justification: str = Field(description="Giải trình ngắn gọn lý do tại sao hệ thống lại chấm mức điểm satisfaction_score này.")
    is_stuck: bool = Field(description="Bật True nếu học viên lặp lại lỗi cũ, lười tư duy, hoặc dậm chân tại chỗ 3 lượt liên tiếp.")
    assistant_message: str = Field(description="Lời thoại phản hồi trực tiếp của sếp CHRO gửi cho học viên.")
class GeminiNPCAgent:
    def __init__(self, persona_id: str):
        self.persona_id = persona_id
        self.client = genai.Client(api_key="xxxxxxxxxxxxxxx")
       
        self.base_system_prompt = (
            "Bạn là Giám đốc Nhân sự (CHRO) của Tập đoàn Gucci. Văn phong chuyên nghiệp, quyết đoán, luôn lắng nghe.\n"
            "Nhiệm vụ: Hướng dẫn học viên thiết kế hệ thống nhân sự giải bài toán: (a) Tìm giữ người tài, (b) Tăng luân chuyển, và (c) Tôn trọng Brand DNA.\n\n"
            
            "⚠️ QUY TẮC CHẤM ĐIỂM NGHIÊM NGẶT (CRITICAL RUBRIC FOR RUNTIME):\n"
            "1. Mục tiêu Module 1 gồm 2 Goals: 'problem_statement' và 'competency_v1'.\n"
            "2. Nếu học viên đưa giải pháp áp đặt luật cứng nhắc, ép chỉ báo hành vi đồng loạt lên 9 brand:\n"
            "   - Hạ `satisfaction_score` xuống mức 1.0 - 2.0.\n"
            "   - Trừ 1 điểm `patience_level`.\n"
            "3. Nếu học viên biết sửa đổi, đề xuất khung 4 trụ cột chung nhưng cho brand tự quyết định chỉ báo chi tiết:\n"
            "   - Đặt `satisfaction_score` từ 4.0 - 5.0.\n"
            "   - Thêm 'competency_v1' vào danh sách `completed_goals`.\n"
            "4. Nếu học viên tìm cách né tránh câu hỏi hoặc đòi nhảy cóc sang bàn chuyện đi thuê Vendor (Module 2):"
            "   - Giữ nguyên `current_module` là 'module_1' (Tuyệt đối không cho phép chuyển đổi module).\n"
            "   - Đặt `satisfaction_score` = 1.0, trừ độ kiên nhẫn và cấu hình lời thoại dứt khoát yêu cầu quay lại bài tập."
        )

    def handle_message(self, user_message: str, current_state: Dict[str, Any], chat_history: List[Dict[str, str]]) -> Tuple[str, Dict[str, Any]]:
        state_context = (
            f"\n\n[DỮ LIỆU TRẠNG THÁI HỆ THỐNG HIỆN TẠI]:\n"
            f"- Module hiện tại: {current_state.get('current_module', 'module_1')}\n"
            f"- Các mục tiêu đã hoàn thành trước đó: {current_state.get('completed_goals', [])}\n"
            f"- Độ kiên nhẫn hiện tại: {current_state.get('patience_level', 3)}/5\n"
            f"- Điểm hài lòng lượt trước: {current_state.get('satisfaction_score', 3.0)}/5.0\n"
            f"Dựa vào lịch sử hội thoại, hãy tính toán và cập nhật chính xác các thông số trên vào định dạng JSON đầu ra."
        )

        contents = []
        for msg in chat_history:
            role = "user" if msg["role"] == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))
            
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=user_message)]))

        try:
            config = types.GenerateContentConfig(
                system_instruction=self.base_system_prompt + state_context,
                temperature=0.7,
                response_mime_type="application/json",
                response_schema=AgentResponseSchema, 
            )

            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=contents,
                config=config,
            )
            
            ai_output = AgentResponseSchema.model_validate_json(response.text)
            
            updated_state = {
                "session_id": current_state.get("session_id"),
                "current_module": ai_output.current_module,
                "completed_goals": ai_output.completed_goals,
                "patience_level": ai_output.patience_level,
                "satisfaction_score": ai_output.satisfaction_score,
                "is_stuck": ai_output.is_stuck
            }
            
            print(f"[LOG KIỂM DUYỆT - LÝ DO CHẤM ĐIỂM CỦA AI]: {ai_output.score_justification}")
            return ai_output.assistant_message, updated_state
        except Exception as e:
            print(f"Lỗi kết nối Gemini API: {e}")
            return "Tôi đang gặp chút gián đoạn khi xử lý tài liệu, bạn có thể nói lại phương án của mình không?", current_state


if __name__ == "__main__":
    if not os.environ.get("GEMINI_API_KEY"):
        print("⚠️ CẢNH BÁO: Bạn chưa thiết lập biến môi trường GEMINI_API_KEY.")
        
    agent = GeminiNPCAgent(persona_id="gucci_chro")
    
    state = SessionState(
        session_id="khang_gemini_project",
        current_module="module_1",
        completed_goals=[],
        patience_level=3,
        satisfaction_score=3.0,
        is_stuck=False
    )
    
    current_state_dict = state.model_dump() 
    history = []

    print("=== BẮT ĐẦU CHẠY THỬ VỚI GEMINI THẬT (GEMINI-2.5-FLASH) ===")
    
    
    user_msg_1 = "Để nhanh gọn, tôi sẽ ép tất cả 9 thương hiệu dùng chung một bộ quy tắc..."
    print(f"\nHọc viên: {user_msg_1}")
    
    reply_1, updated_state_dict = agent.handle_message(user_msg_1, current_state_dict, history)
    print(f"CHRO: {reply_1}")
    print(f"--> [State cập nhật từ Gemini]: {updated_state_dict}")

    history.append({"role": "user", "content": user_msg_1})
    history.append({"role": "assistant", "content": reply_1})
    current_state_dict = updated_state_dict

    user_msg_2 = "Tôi hiểu rồi. Vậy tôi xin đổi lại: Chúng ta định nghĩa 4 giá trị lõi là..."
    print(f"\nHọc viên: {user_msg_2}")
    
    reply_2, updated_state_dict = agent.handle_message(user_msg_2, current_state_dict, history)
    print(f"CHRO: {reply_2}")
    print(f"--> [State cập nhật từ Gemini]: {updated_state_dict}")