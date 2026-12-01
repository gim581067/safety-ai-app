// 근로자 화면 고정 문구 (AI 번역이 아니라 미리 적어 둔 것). 없는 언어는 한국어로 보여준다.
export const T = {
  ko: { title: '오늘 조심할 것', n: (n) => `${n}가지`, note: '오늘 특이사항', ok: '확인했어요', done: (n) => `확인 완료 · 오늘 ${n}번째`, report: '위험한 곳 알리기', none: '오늘 TBM이 아직 없어요. 반장님께 물어봐 주세요.', anon: '이름은 남지 않아요', lang: '언어', ai: 'AI 번역' },
  vi: { title: 'Hôm nay cần chú ý', n: (n) => `${n} điều`, note: 'Lưu ý hôm nay', ok: 'Tôi đã xác nhận', done: (n) => `Đã xác nhận · người thứ ${n} hôm nay`, report: 'Báo chỗ nguy hiểm', none: 'Hôm nay chưa có TBM. Hãy hỏi tổ trưởng.', anon: 'Không lưu tên', lang: 'Ngôn ngữ', ai: 'AI dịch' },
  en: { title: 'Watch out today', n: (n) => `${n} things`, note: "Today's note", ok: 'I checked', done: (n) => `Checked · #${n} today`, report: 'Report a hazard', none: 'No TBM yet today. Please ask your supervisor.', anon: 'Your name is not saved', lang: 'Language', ai: 'AI translation' },
  zh: { title: '今天要注意', n: (n) => `${n}件事`, note: '今日特别事项', ok: '我已确认', done: (n) => `已确认 · 今天第${n}位`, report: '报告危险', none: '今天还没有TBM，请问班长。', anon: '不会留下姓名', lang: '语言', ai: 'AI翻译' },
}
export const tr = (lang) => T[lang] || T.ko

export const REPORT_T = {
  ko: { title: '위험한 곳을 봤나요?', photo: '사진 찍기', kind: '어떤 위험인가요?', near: '다칠 뻔했나요?', yes: '네', no: '아니요', text: '한 줄 설명 (선택)', send: '이름 없이 보내기', sent: '보냈어요. 고마워요!', again: '하나 더 알리기', types: ['떨어짐', '넘어짐', '끼임', '맞음', '감전', '기타'] },
  vi: { title: 'Bạn thấy chỗ nguy hiểm?', photo: 'Chụp ảnh', kind: 'Nguy hiểm gì?', near: 'Suýt bị thương?', yes: 'Có', no: 'Không', text: 'Mô tả ngắn (không bắt buộc)', send: 'Gửi không tên', sent: 'Đã gửi. Cảm ơn bạn!', again: 'Báo thêm', types: ['Ngã cao', 'Trượt ngã', 'Kẹp', 'Va đập', 'Điện giật', 'Khác'] },
  en: { title: 'Did you see a hazard?', photo: 'Take a photo', kind: 'What kind?', near: 'Almost got hurt?', yes: 'Yes', no: 'No', text: 'Short note (optional)', send: 'Send without name', sent: 'Sent. Thank you!', again: 'Report another', types: ['Fall', 'Slip/trip', 'Caught', 'Struck', 'Electric', 'Other'] },
  zh: { title: '看到危险的地方了吗？', photo: '拍照', kind: '什么危险？', near: '差点受伤吗？', yes: '是', no: '否', text: '简短说明（可选）', send: '匿名发送', sent: '已发送，谢谢！', again: '再报告一个', types: ['坠落', '滑倒', '夹伤', '撞击', '触电', '其他'] },
}
export const rtr = (lang) => REPORT_T[lang] || REPORT_T.ko
export const REPORT_TYPES = ['떨어짐', '넘어짐', '끼임', '맞음', '감전', '기타']
export const REPORT_ICONS = ['falling', 'directions_walk', 'precision_manufacturing', 'package_2', 'electric_bolt', 'warning']
