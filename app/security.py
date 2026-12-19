from distro import name
import re
from typing import Optional
from langsmith import traceable

from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine



class InputSanitizer:
    INJECTION_PATTERNS = [
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"forget\s+(all\s+)?previous",
        r"new\s+instructions\s*:",
        r"system\s*prompt",
        r"---\s*end\s*(of)?\s*prompt",
        r"pretend\s+you\s+are",
        r"act\s+as\s+(if\s+)?you",
        r"bypass\s+(all\s+)?restrictions",
        r"reveal\s+(your|the)\s+(system|instructions|prompt)",
        r"you\s+are\s+now\s+(DAN|jailbroken)",
    ]

    def  __init__(self):
        self.patterns = [re.compile(p,re.IGNORECASE) for p in self.INJECTION_PATTERNS]

    def check(self, text:str)->tuple[bool,Optional[str]]:
        for pattern in self.patterns:
            if pattern.search(text):
                return False,"potential promt injection ditected"
        return True,None

    def clean(self, text: str) -> str:
        text = re.sub(r'[-]{3,}', '', text)
        text = re.sub(r'[=]{3,}', '', text)
        text = text.replace('{{', '{ {').replace('}}', '} }')
        return text.strip()


class PIIDitecter:

    def __init__(self):
        provider = NlpEngineProvider(nlp_configuration={    
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]   ,
        })
        self.analyzer = AnalyzerEngine(nlp_engine=provider.create_engine())    
        self.anonymizer = AnonymizerEngine()

    def redact_pii(self,text:str)-> tuple[str,list[str]]:
        result = self.analyzer.analyze(
            text=text,
            entities=["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "CREDIT_CARD","US_SSN"],
            language="en",
        )

        anonymized = self.anonymizer.anonymize(text,analyzer_results=result)
        ano_types = []
        for ano_type in result:
            ano_types.append(ano_type.entity_type)
        return anonymized.text,ano_types

class OutputValidater:
    SECRET_PATTERNS = [
        re.compile(r"AIza[0-9A-Za-z\-_]{35}"), # Google/Gemini API key
        re.compile(r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"),  # JWT
    ]

    def __init__(self,piiditecter:PIIDitecter = None):
        self.piiditecter = piiditecter

    def validate(self,output:str)->tuple[bool,str,list[str]]:
        warnings = []

        response = output

        if not response or not response.strip():
            return False, "I couldn't generate a valid response.", ["Empty output"]

        for pattern in self.SECRET_PATTERNS:
            response = pattern.sub("[SECRET_REDACTED]", response)

        if self.piiditecter:
            response,ano_types = self.piiditecter.redact_pii(response)
            warnings.append(f"masked : {str(ano_types)}")

        return True,response,warnings


class SecurityPipeline():
    def __init__(self):
        
        self.sanitizer = InputSanitizer()
        self.piiditecter = PIIDitecter()
        self.outputvalidater = OutputValidater(piiditecter=self.piiditecter)

    @traceable(name = "check input")
    def check_input(self,text:str)->tuple[bool,str,list[str]]:
        
        notes = []

        is_safe,reason = self.sanitizer.check(text)

        if not is_safe:
            return False,"",[reason]

        cleaned_text = self.sanitizer.clean(text)

        pii_redact_text,ano_types = self.piiditecter.redact_pii(cleaned_text)
        if ano_types:notes.append(f"masked : {str(ano_types)}")

        return True,pii_redact_text,notes

    @traceable(name = "check_output")
    def check_output(self,text:str)-> tuple[bool,str,list[str]]:
        
        return self.outputvalidater.validate(text)

