from detection.context import CompanyInfo

TCS = CompanyInfo("TCS", ("tcs", "tata consultancy services"), ("tcs.com",))
INFOSYS = CompanyInfo("Infosys", ("infosys",), ("infosys.com",))
COGNIZANT = CompanyInfo("Cognizant", ("cognizant", "cts"), ("cognizant.com",))

KNOWN = (TCS, INFOSYS, COGNIZANT)