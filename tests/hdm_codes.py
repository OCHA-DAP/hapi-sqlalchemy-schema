"""Test codes that differ between HAPI's enums and the HDM vocabularies"""

from hapi_schema.utils.enums import Gender
from hapi_schema.utils.hdm import HDM_ENABLED

FEMALE = "F" if HDM_ENABLED else "f"
REFUGEE = "REFUGEE" if HDM_ENABLED else "REF"
# Any valid gender: HDM has no "all" term
ANY_GENDER = Gender.U if HDM_ENABLED else Gender.ALL
