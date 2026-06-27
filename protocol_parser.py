import re
from typing import List, Dict

class ProtocolParser:
    def parse_protocol(self, protocol_text: str, document_text: str = '') -> List[Dict]:
        """
        Парсинг протокола разногласий
        """
        changes = []
        
        # 1. Замена: "пункт 1.2 изложить в редакции ..."
        replace_pattern = r'(?:пункт|п\.)[\s\-]+([\d\.]+)[\s\-]+(?:изложить|заменить)[\s\-]+(?:в редакции|на)[\s\-]*["\']?([^"\']+)["\']?'
        matches = re.findall(replace_pattern, protocol_text, re.IGNORECASE | re.DOTALL)
        
        for match in matches:
            changes.append({
                'type': 'replace',
                'section': match[0].strip(),
                'new_text': match[1].strip()
            })
        
        # 2. Добавление: "добавить пункт 2.3 ..."
        add_pattern = r'(?:добавить|включить)[\s\-]+(?:пункт|п\.)[\s\-]+([\d\.]+)[\s\-]*["\']?([^"\']+)["\']?'
        matches = re.findall(add_pattern, protocol_text, re.IGNORECASE | re.DOTALL)
        
        for match in matches:
            changes.append({
                'type': 'add',
                'section': match[0].strip(),
                'new_text': match[1].strip()
            })
        
        # 3. Удаление: "удалить пункт 3.1" или "удалить пункт 3"
        delete_pattern = r'(?:удалить|исключить)[\s\-]+(?:пункт|п\.)[\s\-]+([\d\.]+)'
        matches = re.findall(delete_pattern, protocol_text, re.IGNORECASE)
        
        for match in matches:
            section = match[0].strip()
            print(f"🔍 Найдено удаление: {section}")
            
            # Если есть точка — удаляем подпункт
            if '.' in section:
                changes.append({
                    'type': 'delete',
                    'section': section
                })
            else:
                # Если нет точки — ищем все подпункты с этим номером
                print(f"⚠️ Ищем подпункты с номером {section} в документе...")
                sub_items_pattern = rf'{re.escape(section)}\.\d+'
                sub_items = re.findall(sub_items_pattern, document_text)
                if sub_items:
                    for item in sub_items:
                        print(f"🗑️ Добавляю удаление подпункта: {item}")
                        changes.append({
                            'type': 'delete',
                            'section': item
                        })
                else:
                    # Если нет подпунктов — удаляем раздел
                    print(f"⚠️ Подпунктов не найдено, удаляю раздел {section}")
                    changes.append({
                        'type': 'delete',
                        'section': section
                    })
        
        return changes
    
    def apply_changes(self, document_text: str, changes: List[Dict]) -> str:
        """
        Применение изменений к документу
        """
        modified_text = document_text
        
        # Сортируем изменения: сначала удаления, потом замены, потом добавления
        delete_changes = [c for c in changes if c['type'] == 'delete']
        replace_changes = [c for c in changes if c['type'] == 'replace']
        add_changes = [c for c in changes if c['type'] == 'add']
        
        # 1. Удаления
        for change in delete_changes:
            section = change['section']
            print(f"🗑️ Удаляю: {section}")
            
            # Ищем и удаляем подпункт или раздел
            patterns = [
                rf'[ \t]*{re.escape(section)}\s+[^\n]+',
                rf'[ \t]*{re.escape(section)}\.\s+[^\n]+',
            ]
            
            for pattern in patterns:
                if re.search(pattern, modified_text, re.IGNORECASE):
                    modified_text = re.sub(pattern, '', modified_text, flags=re.IGNORECASE)
                    print(f"✅ Удалено: {section}")
                    break
        
        # 2. Замены
        for change in replace_changes:
            section = change['section']
            new_text = change['new_text']
            
            print(f"🔄 Заменяю: {section} → {new_text}")
            
            pattern = rf'({re.escape(section)}[\s\.\-:]+)[^\n]+'
            replacement = rf'\1{new_text}'
            modified_text = re.sub(pattern, replacement, modified_text, flags=re.IGNORECASE)
        
        # 3. Добавления
        for change in add_changes:
            section = change['section']
            new_text = change['new_text']
            new_item = f"{section} {new_text}"
            
            print(f"➕ Добавляю: {section}")
            
            if '.' in section:
                main_section = section.split('.')[0]
                pattern = rf'{re.escape(main_section)}\.\d+'
                matches = re.findall(pattern, modified_text)
                if matches:
                    last = matches[-1]
                    modified_text = re.sub(
                        rf'({re.escape(last)}[^\n]+)',
                        rf'\1\n{new_item}',
                        modified_text
                    )
                else:
                    modified_text += f"\n{new_item}"
            else:
                modified_text += f"\n{new_item}"
        
        # Убираем лишние пустые строки
        modified_text = re.sub(r'\n\s*\n', '\n', modified_text)
        modified_text = modified_text.strip()
        
        return modified_text