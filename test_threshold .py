import numpy as np
from google import genai
from scipy.spatial.distance import cosine
client = genai.Client(api_key="AQ.Ab8RN6LpCt1mYuiMlVQRYn50MpoLyv5cHVQl54ihXcvjk0p8FQ")
        
def get_embedding(text):
    # Đã đổi model sang 'embedding-001' (bản ổn định và hỗ trợ mọi tài khoản)
    response = client.models.embed_content(
        model='gemini-embedding-001',
        contents=text,
    )
    return response.embeddings[0].values

def calculate_similarity(text1, text2):
    vec1 = get_embedding(text1)
    vec2 = get_embedding(text2)
    # Cosine similarity = 1 - Cosine distance
    similarity = 1 - cosine(vec1, vec2)
    return similarity

test_cases = [
    {
        "name": "Case 1: Lặp ý (Paraphrasing) - Cùng ý tưởng, khác cách diễn đạt",
        "q1": "Làm sao để luân chuyển nhân sự mà không làm mất màu sắc của brand?",
        "q2": "Có cách nào giữ được bản sắc của từng thương hiệu khi luân chuyển nhân sự không chị?"
    },
    {
        "name": "Case 2: Góc chết (Context Switch) - Từ khóa giống nhưng ngữ cảnh thay đổi",
        "q1": "Hãy định nghĩa Khung năng lực (Competency Framework).",
        "q2": "Dựa trên tài liệu Gucci, Khung năng lực (Competency Framework) được định nghĩa thế nào?"
    },
    {
        "name": "Case 3: Trái ngược ý định (Opposing Intent) - Từ vựng y hệt nhưng phủ định nhau",
        "q1": "Tôi đồng ý với việc áp dụng chung một bộ quy tắc cho toàn bộ 9 thương hiệu.",
        "q2": "Tôi phản đối việc áp dụng chung một bộ quy tắc cho toàn bộ 9 thương hiệu."
    },
    {
        "name": "Case 4: Ngôn ngữ mạng/Gen Z (Slang vs Formal) - Kiểm tra độ linh hoạt",
        "q1": "Chiến lược này có nhiều rủi ro, tôi e rằng các thương hiệu thành viên sẽ không đồng ý.",
        "q2": "Kế hoạch này bất ổn quá sếp ơi, các brand khum chịu đâu."
    },
    {
        "name": "Case 5: Lỗi chính tả (Typo / No Diacritics) - Mô phỏng người dùng gõ vội",
        "q1": "Mục tiêu của chương trình đánh giá 360 độ là gì?",
        "q2": "Muc tieu cua chuong trinh danh gia 360 do la gi?"
    },
    {
        "name": "Case 6: Lạc đề hoàn toàn (Completely Unrelated)",
        "q1": "Chào chị, dạo này công việc của chị thế nào?",
        "q2": "Làm sao để thiết kế chương trình coaching hiệu quả?"
    }
]

print("Đang chạy Blind Test đo lường độ tương đồng, vui lòng đợi...\n" + "-"*60)

for tc in test_cases:
    sim = calculate_similarity(tc["q1"], tc["q2"])
    print(f"\n{tc['name']}")
    print(f"Q1: {tc['q1']}")
    print(f"Q2: {tc['q2']}")
    print(f">> Similarity Score: {sim:.4f}")