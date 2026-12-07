from typing import Annotated, Literal, Optional

from pydantic import BaseModel, EmailStr, Field, StringConstraints, model_validator

Rating = Annotated[int, Field(ge=1, le=5)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class LoginIn(BaseModel):
    username: str = Field(max_length=200)
    password: str = Field(max_length=200)


class Answers(BaseModel):
    q1_experience: Rating
    q2_talks: Rating
    q3_return: Rating
    q4_venue: Rating
    q5_sponsors: Literal["yes", "no"]
    q6_comments: Optional[str] = Field(default=None, max_length=2000)


class SubmissionIn(BaseModel):
    anonymous: bool
    name: Optional[Name] = None
    email: Optional[EmailStr] = None
    answers: Answers

    @model_validator(mode="after")
    def check_identity(self):
        if self.anonymous:
            # Never store identity on an anonymous response, even if the client sent it.
            self.name = None
            self.email = None
        elif not self.name or not self.email:
            raise ValueError("Name and email are required when not anonymous.")
        return self
