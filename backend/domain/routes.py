"""Mount inventory, rubbings, sealed access and correction tracking."""
from fastapi import APIRouter
from domain import analysis_routes,correction_routes,exemplar_routes,flip_calibration_routes,opening_routes,rubbing_routes,stock_routes
router=APIRouter()
for section in (stock_routes,rubbing_routes,exemplar_routes,analysis_routes,opening_routes,correction_routes,flip_calibration_routes):
    router.include_router(section.router)
