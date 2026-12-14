from pydantic import BaseModel, ConfigDict, Field  # pyright: ignore[reportMissingImports]


class CountryDetails(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", strict=True)

    capital: str = Field(min_length=1)
    population: int = Field(ge=0, le=2**63 - 1)
    area: float = Field(ge=0, allow_inf_nan=False)


class Country(CountryDetails):
    name: str = Field(min_length=1)
