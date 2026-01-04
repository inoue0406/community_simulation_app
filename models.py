from dataclasses import dataclass
from enum import Enum
from typing import Optional


class HouseholdType(Enum):
    SINGLE = "single"              # 1人世帯
    COUPLE = "couple"              # 夫婦のみ
    NUCLEAR = "nuclear"            # 核家族（親+子供）
    SINGLE_PARENT = "single_parent"  # ひとり親家庭


class BuildingType(Enum):
    DETACHED = "detached"      # 戸建て（木造、1世帯）
    APARTMENT = "apartment"    # 集合住宅（RC、複数世帯）


class ZoneType(Enum):
    RESIDENTIAL_DETACHED = "residential_detached"  # 戸建て住宅地
    RESIDENTIAL_MIXED = "residential_mixed"        # 集合住宅・混合地域


@dataclass
class Zone:
    id: int
    zone_type: ZoneType
    x_min: float
    x_max: float
    y_min: float
    y_max: float

    def contains(self, x: float, y: float) -> bool:
        """指定座標がこのゾーン内にあるかチェック"""
        return self.x_min <= x <= self.x_max and self.y_min <= y <= self.y_max


@dataclass
class Building:
    id: int
    x: float
    y: float
    building_type: BuildingType
    capacity: int               # 最大世帯数
    built_year: int             # 建築年
    lifespan: int               # 耐用年数（木造30年、RC50年）
    zone_id: Optional[int] = None
    demolished_year: Optional[int] = None

    def is_habitable(self, year: int) -> bool:
        """指定年に居住可能かチェック"""
        if self.demolished_year is not None:
            return False
        if year < self.built_year:
            return False
        return (year - self.built_year) < self.lifespan

    def get_expiration_year(self) -> int:
        """耐用年数が切れる年を取得"""
        return self.built_year + self.lifespan

    def years_remaining(self, year: int) -> int:
        """残り耐用年数を取得"""
        return max(0, self.get_expiration_year() - year)


@dataclass
class Household:
    id: int
    x: float  # 世帯の基準位置
    y: float
    created_year: int
    dissolved_year: Optional[int] = None
    household_type: HouseholdType = HouseholdType.SINGLE
    building_id: Optional[int] = None  # 所属する建物

    def is_active(self, year: int) -> bool:
        """指定年に世帯が存在するかチェック"""
        if self.dissolved_year is None:
            return year >= self.created_year
        return self.created_year <= year < self.dissolved_year


# 世帯内メンバーの配置オフセット
HOUSEHOLD_OFFSETS = {
    "parent1": (0.0, 0.0),
    "parent2": (2.0, 0.0),
    "child0": (-1.0, 2.0),
    "child1": (1.0, 2.0),
    "child2": (3.0, 2.0),
    "child3": (0.0, 4.0),
    "child4": (2.0, 4.0),
    "single": (0.0, 0.0),
}


def get_member_offset(role: str, child_index: int = 0) -> tuple:
    """世帯内の役割に応じた配置オフセットを取得"""
    if role == "child":
        key = f"child{min(child_index, 4)}"
        if key in HOUSEHOLD_OFFSETS:
            return HOUSEHOLD_OFFSETS[key]
        # 5人目以降は追加の行に配置
        row = child_index // 3
        col = child_index % 3
        return (col * 2.0, (row + 1) * 2.0)
    return HOUSEHOLD_OFFSETS.get(role, (0.0, 0.0))


@dataclass
class Person:
    id: int
    x: float  # 世帯の基準位置
    y: float
    birth_year: int
    gender: str = "male"  # "male" or "female"
    death_year: Optional[int] = None

    # 世帯・家族関係
    household_id: Optional[int] = None
    mother_id: Optional[int] = None
    father_id: Optional[int] = None
    spouse_id: Optional[int] = None

    # 世帯内の配置オフセット
    household_offset_x: float = 0.0
    household_offset_y: float = 0.0

    def is_alive(self, year: int) -> bool:
        if self.death_year is None:
            return year >= self.birth_year
        return self.birth_year <= year < self.death_year

    def get_age(self, year: int) -> int:
        """指定年での年齢を計算"""
        return year - self.birth_year

    def is_adult(self, year: int) -> bool:
        """成人(18歳以上)かどうか"""
        return self.get_age(year) >= 18

    def is_childbearing_age(self, year: int) -> bool:
        """出産可能年齢(15-49歳の女性)かどうか"""
        if self.gender != "female":
            return False
        age = self.get_age(year)
        return 15 <= age <= 49

    def get_display_position(self) -> tuple:
        """表示用の位置（世帯基準位置+オフセット）を取得"""
        return (self.x + self.household_offset_x, self.y + self.household_offset_y)
