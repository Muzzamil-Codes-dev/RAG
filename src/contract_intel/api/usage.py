"""GET /usage: how the live app is doing. It needs no loaded contracts."""

from __future__ import annotations

import logging
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from contract_intel.api.deps import UsageDep, admin_only
from contract_intel.api.schemas import UsageSummary

log = logging.getLogger("contract_intel.api")
router = APIRouter()


@router.get("/usage", dependencies=[Depends(admin_only)])
def usage(store: UsageDep, days: Annotated[int, Query(ge=1, le=90)] = 7) -> UsageSummary:
    if store is None:
        raise HTTPException(503, "This server does not record usage.")
    try:
        return UsageSummary(**store.summary(days))
    except (sqlite3.Error, OSError) as err:
        log.warning("usage could not be read: %s", type(err).__name__)
        raise HTTPException(503, "The usage record could not be read.") from err
