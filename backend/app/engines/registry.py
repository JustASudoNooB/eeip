"""Engine registry — order = UI render order; golden-rule sweep covers all."""
from app.engines.business_quality import BusinessQualityEngine
from app.engines.company import CompanyEngine
from app.engines.financial import FinancialEngine
from app.engines.industry import IndustryEngine
from app.engines.research_priority import ResearchPriorityEngine
from app.engines.thesis import InvestmentThesisEngine
from app.engines.valuation import ValuationEngine

ENGINES = [ResearchPriorityEngine(), InvestmentThesisEngine(), CompanyEngine(),
           FinancialEngine(), BusinessQualityEngine(), ValuationEngine(), IndustryEngine()]
