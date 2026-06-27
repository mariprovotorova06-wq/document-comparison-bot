import re
from typing import List, Dict, Tuple

class DocumentComparator:
    def compare_documents(self, doc1_text: str, doc2_text: str) -> Dict:
        print("\n" + "=" * 60)
        print("🔍 ОТЛАДКА: СРАВНЕНИЕ ДОКУМЕНТОВ")
        print("=" * 60)
        print(f"📄 Документ 1 (первые 300 символов):\n{doc1_text[:300]}")
        print("-" * 60)
        print(f"📄 Документ 2 (первые 300 символов):\n{doc2_text[:300]}")
        print("=" * 60)
        
        items1 = self._extract_sub_items(doc1_text)
        items2 = self._extract_sub_items(doc2_text)
        
        print(f"🔍 Найдено пунктов в документе 1: {len(items1)}")
        print(f"🔍 Найдено пунктов в документе 2: {len(items2)}")
        print(f"📋 Пункты doc1: {list(items1.keys())}")
        print(f"📋 Пункты doc2: {list(items2.keys())}")
        print("=" * 60)
        
        differences = {
            'added': [],
            'removed': [],
            'changed': []
        }
        
        all_numbers = set(items1.keys()) | set(items2.keys())
        
        for number in sorted(all_numbers):
            text1 = items1.get(number, '')
            text2 = items2.get(number, '')
            
            if number not in items1:
                differences['added'].append({
                    'section': number,
                    'text': text2
                })
            elif number not in items2:
                differences['removed'].append({
                    'section': number,
                    'text': text1
                })
            elif text1 != text2:
                differences['changed'].append({
                    'section': number,
                    'old': text1,
                    'new': text2
                })
        
        return differences
    
    def _extract_sub_items(self, text: str) -> Dict[str, str]:
        items = {}
        
        # ПРОСТОЙ ПАТТЕРН
        pattern = r'(\d+\.\d+)\s+(.+)'
        matches = re.findall(pattern, text, re.IGNORECASE)
        
        print(f"🔎 Найдено совпадений по паттерну: {len(matches)}")
        for m in matches[:5]:
            print(f"   → {m[0]}: {m[1][:50]}...")
        
        for match in matches:
            number = match[0].strip()
            content = match[1].strip()
            if content and len(content) > 2:
                items[number] = content
        
        # ЕСЛИ НИЧЕГО НЕ НАШЛИ — ПОПРОБУЕМ ДРУГОЙ ПАТТЕРН
        if not items:
            print("⚠️ ПЕРВЫЙ ПАТТЕРН НЕ СРАБОТАЛ. ПРОБУЕМ ВТОРОЙ...")
            # Ищем: номер.номер с точкой или без
            pattern2 = r'(\d+\.\d+)[\.\s\-:]+([^\n]+)'
            matches2 = re.findall(pattern2, text, re.IGNORECASE)
            print(f"🔎 Найдено совпадений по второму паттерну: {len(matches2)}")
            for match in matches2:
                number = match[0].strip()
                content = match[1].strip()
                if content and len(content) > 2:
                    items[number] = content
        
        # ЕСЛИ ВСЁ ЕЩЁ НИЧЕГО — ПОПРОБУЕМ ТРЕТИЙ
        if not items:
            print("⚠️ ВТОРОЙ ПАТТЕРН НЕ СРАБОТАЛ. ПРОБУЕМ ТРЕТИЙ...")
            # Ищем просто номер с точкой
            pattern3 = r'(\d+\.\d+)\s*([^\n]+)'
            matches3 = re.findall(pattern3, text, re.IGNORECASE)
            print(f"🔎 Найдено совпадений по третьему паттерну: {len(matches3)}")
            for match in matches3:
                number = match[0].strip()
                content = match[1].strip()
                if content and len(content) > 2:
                    items[number] = content
        
        return items
    
    def generate_diff_report(self, differences: Dict) -> str:
        report = []
        report.append("=" * 60)
        report.append("📊 ОТЧЕТ О РАЗЛИЧИЯХ В ДОКУМЕНТАХ")
        report.append("=" * 60)
        report.append("")
        
        total_changes = len(differences['added']) + len(differences['removed']) + len(differences['changed'])
        
        if total_changes == 0:
            report.append("✅ Документы идентичны. Различий не найдено.")
            return '\n'.join(report)
        
        if differences['removed']:
            report.append("➖ УДАЛЁННЫЕ ПУНКТЫ:")
            for item in differences['removed']:
                report.append(f"  • {item['section']}: {item['text'][:150]}")
            report.append("")
        
        if differences['added']:
            report.append("➕ ДОБАВЛЕННЫЕ ПУНКТЫ:")
            for item in differences['added']:
                report.append(f"  • {item['section']}: {item['text'][:150]}")
            report.append("")
        
        if differences['changed']:
            report.append("🔄 ИЗМЕНЁННЫЕ ПУНКТЫ:")
            for change in differences['changed']:
                report.append(f"  • Пункт {change['section']}:")
                report.append(f"    Было: {change['old'][:150]}")
                report.append(f"    Стало: {change['new'][:150]}")
                report.append("")
        
        return '\n'.join(report)