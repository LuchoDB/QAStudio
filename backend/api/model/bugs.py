from pydantic import Field
from sqlmodel import SQLModel

from api.model.users import GetUsersResponse


class CreateBugRequest(SQLModel):
    title: str
    description: str
    project: str = "E-Commerce Web"
    module: str
    severity: int = Field(default=3, ge=1, le=5)
    is_resolved: bool = False
    screenshot_url: str | None = None


class CreateBugResponse(SQLModel):
    id: int


class UploadScreenshotResponse(SQLModel):
    screenshot_url: str


class GetBugsResponse(SQLModel):
    id: int
    title: str
    project: str = "E-Commerce Web"
    module: str
    severity: int
    is_resolved: bool
    screenshot_url: str | None = None
    reporter_id: int | None = None


class GetBugDetailResponse(GetBugsResponse):
    description: str
    reporter_id: int | None = None
    reporter: GetUsersResponse | None = None


class DeleteBugResponse(SQLModel):
    msg: str
