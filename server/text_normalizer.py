import re

class TeluguTextNormalizer:
    def __init__(self):
        self.digit_map = {
            '0': 'సున్నా', '1': 'ఒకటి', '2': 'రెండు', '3': 'మూడు', '4': 'నాలుగు',
            '5': 'ఐదు', '6': 'ఆరు', '7': 'ఏడు', '8': 'ఎనిమిది', '9': 'తొమ్మిది'
        }
        
        self.tens_map = {
            '10': 'పది', '20': 'ఇరవై', '30': 'ముప్పై', '40': 'నలభై',
            '50': 'యాభై', '60': 'అరవై', '70': 'డెబ్బై', '80': 'ఎనభై', '90': 'తొంభై'
        }
        
        self.hundreds_map = {
            '100': 'వంద', '1000': 'వేయి'
        }
    
    def normalize(self, text):
        """Full text normalization pipeline"""
        # Expand numbers
        text = self._expand_numbers(text)
        
        # Normalize punctuation
        text = self._normalize_punctuation(text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Ensure sentence endings
        if text and text[-1] not in '.!?।':
            text += '.'
        
        return text
    
    def _expand_numbers(self, text):
        """Convert digits to Telugu words"""
        def replace_number(match):
            num = match.group(0)
            try:
                return self._number_to_telugu(int(num))
            except:
                return num
        
        # Match numbers
        return re.sub(r'\d+', replace_number, text)
    
    def _number_to_telugu(self, num):
        """Convert integer to Telugu words"""
        if num == 0:
            return 'సున్నా'
        
        if num < 10:
            return self.digit_map[str(num)]
        
        if num < 20:
            teens = {
                10: 'పది', 11: 'పదకొండు', 12: 'పండ్రెండు', 13: 'పదమూడు',
                14: 'పద్నాలుగు', 15: 'పదిహేను', 16: 'పదహారు', 17: 'పదిహేడు',
                18: 'పద్దెనిమిది', 19: 'పందొమ్మిది'
            }
            return teens.get(num, str(num))
        
        if num < 100:
            tens = (num // 10) * 10
            ones = num % 10
            result = self.tens_map.get(str(tens), '')
            if ones > 0:
                result += ' ' + self.digit_map[str(ones)]
            return result
        
        if num < 1000:
            hundreds = num // 100
            remainder = num % 100
            result = self.digit_map[str(hundreds)] + ' వంద'
            if remainder > 0:
                result += ' ' + self._number_to_telugu(remainder)
            return result
        
        if num < 100000:
            thousands = num // 1000
            remainder = num % 1000
            result = self._number_to_telugu(thousands) + ' వేయి'
            if remainder > 0:
                result += ' ' + self._number_to_telugu(remainder)
            return result
        
        # For larger numbers, just return as is
        return str(num)
    
    def _normalize_punctuation(self, text):
        """Standardize punctuation"""
        # Replace multiple punctuation with single
        text = re.sub(r'[.]{2,}', '.', text)
        text = re.sub(r'[!]{2,}', '!', text)
        text = re.sub(r'[?]{2,}', '?', text)
        
        # Ensure space after punctuation
        text = re.sub(r'([.!?।])([^\s])', r'\1 \2', text)
        
        # Remove spaces before punctuation
        text = re.sub(r'\s+([.!?,;:])', r'\1', text)
        
        return text
