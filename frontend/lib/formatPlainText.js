/** 去掉 Markdown 装饰，保留换行，供聊天气泡展示 */
export function formatPlainText(text) {
  if (!text || typeof text !== 'string') return '';
  return text
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/\*([^*\n]+)\*/g, '$1')
    .replace(/^#{1,6}\s*/gm, '')
    .replace(/```[\s\S]*?```/g, '')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/^[\-\*]\s+/gm, '· ')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}
