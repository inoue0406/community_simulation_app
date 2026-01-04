from typing import Dict, List, Optional

import numpy as np
from models import (
    Person, Household, HouseholdType, get_member_offset,
    Building, BuildingType, Zone, ZoneType
)


# Japan Life Table mortality rates (per year) by age and gender
# Based on 厚生労働省 簡易生命表 (2022)
# Format: (min_age, max_age, male_rate, female_rate)
JAPAN_MORTALITY_RATES = [
    (0, 0, 0.00185, 0.00176),      # Infant mortality
    (1, 4, 0.00019, 0.00016),
    (5, 9, 0.00008, 0.00006),
    (10, 14, 0.00010, 0.00006),
    (15, 19, 0.00028, 0.00014),
    (20, 24, 0.00044, 0.00020),
    (25, 29, 0.00046, 0.00023),
    (30, 34, 0.00053, 0.00030),
    (35, 39, 0.00072, 0.00044),
    (40, 44, 0.00104, 0.00062),
    (45, 49, 0.00163, 0.00091),
    (50, 54, 0.00265, 0.00139),
    (55, 59, 0.00427, 0.00204),
    (60, 64, 0.00679, 0.00298),
    (65, 69, 0.01077, 0.00454),
    (70, 74, 0.01702, 0.00752),
    (75, 79, 0.02917, 0.01368),
    (80, 84, 0.05318, 0.02704),
    (85, 89, 0.10128, 0.05769),
    (90, 94, 0.17910, 0.11703),
    (95, 95, 0.28440, 0.21067),
    (96, 96, 0.31000, 0.23500),
    (97, 97, 0.34000, 0.26000),
    (98, 98, 0.37000, 0.29000),
    (99, 99, 0.40000, 0.32000),
    (100, 100, 0.43000, 0.35000),
    (101, 101, 0.47000, 0.39000),
    (102, 102, 0.52000, 0.44000),
    (103, 103, 0.58000, 0.50000),
    (104, 104, 0.65000, 0.57000),
    (105, 120, 1.00000, 1.00000),  # 105歳以上は生命表に従い100%死亡
]


def get_mortality_rate(age: int, gender: str) -> float:
    """Get mortality rate for a specific age and gender based on Japan life table."""
    for min_age, max_age, male_rate, female_rate in JAPAN_MORTALITY_RATES:
        if min_age <= age <= max_age:
            return female_rate if gender == "female" else male_rate
    # Default for very old (105+): 100% mortality per Japan life table
    return 1.0


# Predefined age distributions (percentage by age group)
AGE_DISTRIBUTIONS = {
    "japan": {
        # Japan's population structure (2020s data - aging society)
        "name": "Japan (Aging Society)",
        "distribution": [
            (0, 4, 3.8),
            (5, 9, 4.2),
            (10, 14, 4.5),
            (15, 19, 4.8),
            (20, 24, 5.0),
            (25, 29, 5.2),
            (30, 34, 5.5),
            (35, 39, 6.0),
            (40, 44, 7.0),
            (45, 49, 8.0),
            (50, 54, 7.5),
            (55, 59, 7.0),
            (60, 64, 7.0),
            (65, 69, 7.0),
            (70, 74, 7.0),
            (75, 79, 5.5),
            (80, 89, 5.0),
        ],
    },
    "developing": {
        # Developing country pyramid (young population)
        "name": "Developing Country (Young)",
        "distribution": [
            (0, 4, 12.0),
            (5, 9, 11.0),
            (10, 14, 10.0),
            (15, 19, 9.5),
            (20, 24, 9.0),
            (25, 29, 8.5),
            (30, 34, 8.0),
            (35, 39, 7.0),
            (40, 44, 6.0),
            (45, 49, 5.0),
            (50, 54, 4.5),
            (55, 59, 3.5),
            (60, 64, 2.5),
            (65, 69, 1.5),
            (70, 74, 1.0),
            (75, 89, 1.0),
        ],
    },
    "uniform": {
        # Uniform distribution across ages
        "name": "Uniform (0-80)",
        "distribution": [
            (0, 80, 100.0),
        ],
    },
    "all_zero": {
        # Everyone starts at age 0 (original behavior)
        "name": "All Age 0",
        "distribution": [
            (0, 0, 100.0),
        ],
    },
}

# 日本の世帯サイズ分布（国勢調査2020年ベース）
JAPAN_HOUSEHOLD_DISTRIBUTION = {
    1: 0.34,  # 1人世帯: 34%
    2: 0.27,  # 2人世帯: 27%
    3: 0.17,  # 3人世帯: 17%
    4: 0.13,  # 4人世帯: 13%
    5: 0.06,  # 5人世帯: 6%
    6: 0.03,  # 6人以上: 3%
}

# 年齢・性別別の結婚率（年率）
MARRIAGE_RATES = {
    "male": {
        (18, 24): 0.02,
        (25, 29): 0.08,
        (30, 34): 0.06,
        (35, 39): 0.04,
        (40, 49): 0.02,
        (50, 59): 0.01,
    },
    "female": {
        (18, 24): 0.03,
        (25, 29): 0.10,
        (30, 34): 0.05,
        (35, 39): 0.03,
        (40, 49): 0.01,
    }
}

# 年齢別出生率（日本2020年データベース）
JAPAN_FERTILITY_RATES = [
    (15, 19, 0.003),
    (20, 24, 0.025),
    (25, 29, 0.070),
    (30, 34, 0.095),
    (35, 39, 0.055),
    (40, 44, 0.012),
    (45, 49, 0.001),
]

# 子供が親元を離れる年齢と確率
INDEPENDENCE_AGE_MIN = 18
INDEPENDENCE_RATE = 0.15  # 18歳以上で毎年15%の確率で独立

# 建物タイプ別設定
BUILDING_CONFIGS = {
    BuildingType.DETACHED: {
        "capacity": 1,
        "lifespan": 30,  # 木造30年
        "name_ja": "戸建て",
    },
    BuildingType.APARTMENT: {
        "capacity_range": (4, 20),  # 4〜20世帯
        "lifespan": 50,  # RC造50年
        "name_ja": "集合住宅",
    },
}

# 住民数ベースで戸建て・集合住宅がほぼ同程度になる建物タイプ比率
# 集合住宅は平均12世帯収容するため、住民数で50:50にするには建物数で約12:1が必要
BUILDING_TYPE_RATIO = {
    BuildingType.DETACHED: 0.92,   # 戸建て92%（住民数ベースで約50%）
    BuildingType.APARTMENT: 0.08,  # 集合住宅8%（住民数ベースで約50%）
}

# デフォルトのゾーン設定（左60%が戸建て、右40%が集合住宅）
DEFAULT_ZONES = [
    {
        "zone_type": ZoneType.RESIDENTIAL_DETACHED,
        "x_min": 0, "x_max": 60,
        "y_min": 0, "y_max": 100,
    },
    {
        "zone_type": ZoneType.RESIDENTIAL_MIXED,
        "x_min": 60, "x_max": 100,
        "y_min": 0, "y_max": 100,
    },
]


class SimulationEngine:
    def __init__(
        self,
        initial_population: int = 200,
        birth_rate: float = 0.025,
        death_rate: float = 0.02,
        seed: Optional[int] = None,
        age_distribution: str = "japan",
        custom_age_distribution: Optional[List[tuple]] = None,
        use_life_table: bool = True,
        use_households: bool = True,
        use_buildings: bool = True,  # 建物機能を使用するか
    ):
        self.initial_population = initial_population
        self.birth_rate = birth_rate
        self.death_rate = death_rate
        self.use_life_table = use_life_table
        self.use_households = use_households
        self.use_buildings = use_buildings
        self.rng = np.random.default_rng(seed)
        self.people: List[Person] = []
        self.households: List[Household] = []
        self.buildings: List[Building] = []
        self.zones: List[Zone] = []
        self.next_id = 0
        self.next_household_id = 0
        self.next_building_id = 0

        # Set age distribution
        if custom_age_distribution:
            self.age_distribution = custom_age_distribution
        elif age_distribution in AGE_DISTRIBUTIONS:
            self.age_distribution = AGE_DISTRIBUTIONS[age_distribution]["distribution"]
        else:
            self.age_distribution = AGE_DISTRIBUTIONS["japan"]["distribution"]

    def _generate_initial_age(self) -> int:
        """Generate an age based on the configured age distribution."""
        # Normalize distribution
        total = sum(pct for _, _, pct in self.age_distribution)
        normalized = [(min_age, max_age, pct / total) for min_age, max_age, pct in self.age_distribution]

        # Select age group based on probability
        r = self.rng.random()
        cumulative = 0.0
        for min_age, max_age, prob in normalized:
            cumulative += prob
            if r <= cumulative:
                # Generate random age within this group
                return self.rng.integers(min_age, max_age + 1)

        # Fallback
        return 0

    def _create_person(self, birth_year: int, gender: Optional[str] = None,
                        household: Optional[Household] = None, role: str = "single",
                        child_index: int = 0) -> Person:
        """人を作成（世帯に属する場合は世帯の位置を使用）"""
        if household:
            offset = get_member_offset(role, child_index)
            person = Person(
                id=self.next_id,
                x=household.x,
                y=household.y,
                birth_year=birth_year,
                gender=gender if gender else ("female" if self.rng.random() < 0.5 else "male"),
                household_id=household.id,
                household_offset_x=offset[0],
                household_offset_y=offset[1],
            )
        else:
            person = Person(
                id=self.next_id,
                x=self.rng.uniform(0, 100),
                y=self.rng.uniform(0, 100),
                birth_year=birth_year,
                gender=gender if gender else ("female" if self.rng.random() < 0.5 else "male"),
            )
        self.next_id += 1
        self.people.append(person)
        return person

    def _create_household(self, created_year: int,
                           building: Optional[Building] = None) -> Household:
        """新しい世帯を作成（建物を指定可能）"""
        if building:
            # 建物内に配置
            x = building.x
            y = building.y
            building_id = building.id
        else:
            # 建物なしの場合はランダム配置
            x = self.rng.uniform(5, 95)
            y = self.rng.uniform(5, 95)
            building_id = None

        household = Household(
            id=self.next_household_id,
            x=x,
            y=y,
            created_year=created_year,
            building_id=building_id,
        )
        self.next_household_id += 1
        self.households.append(household)
        return household

    def _assign_household_to_building(self, household: Household, year: int) -> bool:
        """世帯を空き建物に割り当てる"""
        if not self.use_buildings:
            return False

        building = self._get_available_building(year)
        if building:
            household.building_id = building.id
            household.x = building.x
            household.y = building.y
            # 世帯メンバーの位置も更新
            for person in self._get_household_members(household.id, year):
                person.x = building.x
                person.y = building.y
            return True
        return False

    def _sample_household_size(self) -> int:
        """日本の世帯サイズ分布に基づいてサンプリング"""
        r = self.rng.random()
        cumulative = 0.0
        for size, prob in JAPAN_HOUSEHOLD_DISTRIBUTION.items():
            cumulative += prob
            if r <= cumulative:
                return size
        return 1

    def _create_single_household(self, age: int) -> Household:
        """1人世帯を作成"""
        household = self._create_household(created_year=0)
        household.household_type = HouseholdType.SINGLE
        self._create_person(birth_year=-age, household=household, role="single")
        return household

    def _create_couple_household(self, base_age: int) -> Household:
        """夫婦世帯を作成"""
        household = self._create_household(created_year=0)
        household.household_type = HouseholdType.COUPLE

        # 年齢差は-5〜+7歳程度
        age_diff = int(self.rng.integers(-5, 8))

        # 親1（ランダムな性別）
        gender1 = "male" if self.rng.random() < 0.5 else "female"
        parent1 = self._create_person(
            birth_year=-base_age,
            gender=gender1,
            household=household,
            role="parent1"
        )

        # 親2（異性）
        gender2 = "female" if gender1 == "male" else "male"
        parent2 = self._create_person(
            birth_year=-(base_age + age_diff),
            gender=gender2,
            household=household,
            role="parent2"
        )

        # 配偶者関係をリンク
        parent1.spouse_id = parent2.id
        parent2.spouse_id = parent1.id

        return household

    def _create_nuclear_household(self, num_children: int) -> Household:
        """核家族世帯を作成（親+子供）"""
        # 親の年齢を決定（子供の年齢に基づいて逆算）
        # 子供が0-17歳、親は子供+20〜40歳
        youngest_child_age = self.rng.integers(0, 10)
        parent_base_age = youngest_child_age + self.rng.integers(25, 40)

        household = self._create_household(created_year=0)
        household.household_type = HouseholdType.NUCLEAR

        # 夫婦を作成
        age_diff = int(self.rng.integers(-5, 8))
        parent1 = self._create_person(
            birth_year=-parent_base_age,
            gender="male",
            household=household,
            role="parent1"
        )
        parent2 = self._create_person(
            birth_year=-(parent_base_age + age_diff),
            gender="female",
            household=household,
            role="parent2"
        )
        parent1.spouse_id = parent2.id
        parent2.spouse_id = parent1.id

        mother = parent2  # 女性
        father = parent1  # 男性

        # 子供を作成
        for i in range(num_children):
            # 子供の年齢（最年少から順に年上に）
            child_age = youngest_child_age + i * self.rng.integers(1, 5)
            if child_age > 17:
                child_age = 17  # 子供は17歳以下

            child = self._create_person(
                birth_year=-child_age,
                household=household,
                role="child",
                child_index=i
            )
            child.mother_id = mother.id
            child.father_id = father.id

        return household

    def _create_single_parent_household(self, num_children: int) -> Household:
        """ひとり親世帯を作成"""
        youngest_child_age = self.rng.integers(0, 10)
        parent_age = youngest_child_age + self.rng.integers(25, 45)

        household = self._create_household(created_year=0)
        household.household_type = HouseholdType.SINGLE_PARENT

        # ひとり親（女性が多い）
        parent = self._create_person(
            birth_year=-parent_age,
            gender="female" if self.rng.random() < 0.85 else "male",
            household=household,
            role="parent1"
        )

        # 子供を作成
        for i in range(num_children):
            child_age = youngest_child_age + i * self.rng.integers(1, 5)
            if child_age > 17:
                child_age = 17

            child = self._create_person(
                birth_year=-child_age,
                household=household,
                role="child",
                child_index=i
            )
            if parent.gender == "female":
                child.mother_id = parent.id
            else:
                child.father_id = parent.id

        return household

    def initialize(self) -> None:
        """人口と世帯を初期化"""
        self.people = []
        self.households = []
        self.buildings = []
        self.zones = []
        self.next_id = 0
        self.next_household_id = 0
        self.next_building_id = 0

        # ゾーンを初期化
        if self.use_buildings:
            self._initialize_zones()

        if not self.use_households:
            # 従来の動作（世帯なし）
            for _ in range(self.initial_population):
                initial_age = self._generate_initial_age()
                birth_year = -initial_age
                self._create_person(birth_year=birth_year)
            return

        # 予想世帯数を見積もり、建物を先に作成
        avg_household_size = sum(
            size * prob for size, prob in JAPAN_HOUSEHOLD_DISTRIBUTION.items()
        )
        estimated_households = int(self.initial_population / avg_household_size * 1.2)  # 余裕を持たせる

        if self.use_buildings:
            self._initialize_buildings(estimated_households)

        # 世帯ベースの初期化
        remaining_pop = self.initial_population

        while remaining_pop > 0:
            # 世帯サイズをサンプリング
            household_size = self._sample_household_size()
            household_size = min(household_size, remaining_pop)

            if household_size <= 0:
                break

            if household_size == 1:
                # 1人世帯：独身成人または高齢者
                age = self._generate_initial_age()
                if age < 18:
                    age = self.rng.integers(18, 85)  # 成人に調整
                self._create_single_household(age)
                remaining_pop -= 1

            elif household_size == 2:
                # 2人世帯：70%が夫婦、30%がひとり親+子1人
                if self.rng.random() < 0.7:
                    base_age = self.rng.integers(25, 75)
                    self._create_couple_household(base_age)
                else:
                    self._create_single_parent_household(num_children=1)
                remaining_pop -= 2

            else:
                # 3人以上：85%が核家族、15%がひとり親
                num_children = household_size - 2
                if self.rng.random() < 0.85:
                    self._create_nuclear_household(num_children)
                else:
                    self._create_single_parent_household(num_children + 1)
                remaining_pop -= household_size

        # 建物を使用する場合、全世帯を建物に割り当て
        if self.use_buildings:
            for household in self.households:
                if household.building_id is None:
                    self._assign_household_to_building(household, 0)

    def _get_alive_people(self, year: int) -> List[Person]:
        return [p for p in self.people if p.is_alive(year)]

    def _get_active_households(self, year: int) -> List[Household]:
        """指定年にアクティブな世帯を取得"""
        return [h for h in self.households if h.is_active(year)]

    def _get_household_by_id(self, household_id: Optional[int]) -> Optional[Household]:
        """IDで世帯を取得"""
        if household_id is None:
            return None
        for h in self.households:
            if h.id == household_id:
                return h
        return None

    def _get_person_by_id(self, person_id: Optional[int]) -> Optional[Person]:
        """IDで人を取得"""
        if person_id is None:
            return None
        for p in self.people:
            if p.id == person_id:
                return p
        return None

    def _get_building_by_id(self, building_id: Optional[int]) -> Optional[Building]:
        """IDで建物を取得"""
        if building_id is None:
            return None
        for b in self.buildings:
            if b.id == building_id:
                return b
        return None

    def _initialize_zones(self) -> None:
        """ゾーンを初期化"""
        self.zones = []
        for i, zone_config in enumerate(DEFAULT_ZONES):
            zone = Zone(
                id=i,
                zone_type=zone_config["zone_type"],
                x_min=zone_config["x_min"],
                x_max=zone_config["x_max"],
                y_min=zone_config["y_min"],
                y_max=zone_config["y_max"],
            )
            self.zones.append(zone)

    def _get_zone_for_building_type(self, building_type: BuildingType) -> Optional[Zone]:
        """建物タイプに適したゾーンを取得"""
        for zone in self.zones:
            if building_type == BuildingType.DETACHED:
                if zone.zone_type == ZoneType.RESIDENTIAL_DETACHED:
                    return zone
            else:  # APARTMENT
                if zone.zone_type == ZoneType.RESIDENTIAL_MIXED:
                    return zone
        # フォールバック：最初のゾーン
        return self.zones[0] if self.zones else None

    def _select_building_type(self) -> BuildingType:
        """日本の統計に基づいて建物タイプを選択"""
        r = self.rng.random()
        cumulative = 0.0
        for building_type, ratio in BUILDING_TYPE_RATIO.items():
            cumulative += ratio
            if r <= cumulative:
                return building_type
        return BuildingType.DETACHED  # フォールバック

    def _create_building(self, building_type: BuildingType, built_year: int,
                          zone: Optional[Zone] = None) -> Building:
        """新しい建物を作成"""
        config = BUILDING_CONFIGS[building_type]

        # 容量を決定
        if building_type == BuildingType.DETACHED:
            capacity = config["capacity"]
        else:  # APARTMENT
            min_cap, max_cap = config["capacity_range"]
            capacity = int(self.rng.integers(min_cap, max_cap + 1))

        # 位置を決定（ゾーン内にランダム配置）
        if zone:
            x = self.rng.uniform(zone.x_min + 2, zone.x_max - 2)
            y = self.rng.uniform(zone.y_min + 2, zone.y_max - 2)
            zone_id = zone.id
        else:
            x = self.rng.uniform(5, 95)
            y = self.rng.uniform(5, 95)
            zone_id = None

        building = Building(
            id=self.next_building_id,
            x=x,
            y=y,
            building_type=building_type,
            capacity=capacity,
            built_year=built_year,
            lifespan=config["lifespan"],
            zone_id=zone_id,
        )
        self.next_building_id += 1
        self.buildings.append(building)
        return building

    def _get_building_occupancy(self, building_id: int, year: int) -> int:
        """建物の現在の入居世帯数を取得"""
        return sum(
            1 for h in self.households
            if h.building_id == building_id and h.is_active(year)
        )

    def _get_building_vacancy(self, building: Building, year: int) -> int:
        """建物の空き室数を取得"""
        if not building.is_habitable(year):
            return 0
        occupancy = self._get_building_occupancy(building.id, year)
        return max(0, building.capacity - occupancy)

    def _get_available_building(self, year: int,
                                  preferred_type: Optional[BuildingType] = None) -> Optional[Building]:
        """空き建物を探す（同タイプ優先）"""
        available = []
        for building in self.buildings:
            vacancy = self._get_building_vacancy(building, year)
            if vacancy > 0:
                available.append((building, vacancy))

        if not available:
            return None

        # 優先タイプがあればそれを優先
        if preferred_type:
            preferred = [b for b, v in available if b.building_type == preferred_type]
            if preferred:
                return self.rng.choice(preferred)

        # なければランダムに選択
        buildings = [b for b, v in available]
        return self.rng.choice(buildings)

    def _initialize_buildings(self, target_households: int) -> None:
        """初期建物ストックを作成"""
        if not self.use_buildings:
            return

        self.buildings = []
        self.next_building_id = 0

        # 必要な世帯数に基づいて建物を作成
        total_capacity = 0

        while total_capacity < target_households:
            building_type = self._select_building_type()
            zone = self._get_zone_for_building_type(building_type)

            # 建築年をランダムに設定（耐用年数の範囲内）
            config = BUILDING_CONFIGS[building_type]
            max_age = config["lifespan"] - 5  # 最低5年は残っている
            building_age = int(self.rng.integers(0, max_age + 1))
            built_year = -building_age  # 負の値で過去を表現

            building = self._create_building(building_type, built_year, zone)
            total_capacity += building.capacity

    def _get_household_members(self, household_id: int, year: int) -> List[Person]:
        """世帯の生存メンバーを取得"""
        return [
            p for p in self.people
            if p.household_id == household_id and p.is_alive(year)
        ]

    def _count_children_in_household(self, household_id: int, year: int) -> int:
        """世帯内の子供（18歳未満）の数をカウント"""
        members = self._get_household_members(household_id, year)
        return sum(1 for m in members if not m.is_adult(year))

    def _get_marriage_probability(self, age: int, gender: str) -> float:
        """年齢・性別に応じた結婚確率を取得"""
        rates = MARRIAGE_RATES.get(gender, {})
        for (min_age, max_age), rate in rates.items():
            if min_age <= age <= max_age:
                return rate
        return 0.0

    def _get_fertility_rate(self, age: int) -> float:
        """年齢に応じた出生率を取得"""
        for min_age, max_age, rate in JAPAN_FERTILITY_RATES:
            if min_age <= age <= max_age:
                return rate
        return 0.0

    def _move_person_to_household(self, person: Person, household: Household,
                                   role: str, child_index: int = 0) -> None:
        """人を別の世帯に移動"""
        person.household_id = household.id
        person.x = household.x
        person.y = household.y
        offset = get_member_offset(role, child_index)
        person.household_offset_x = offset[0]
        person.household_offset_y = offset[1]

    def _is_living_with_parents(self, person: Person, year: int) -> bool:
        """親と同居しているかチェック"""
        if person.household_id is None:
            return False
        members = self._get_household_members(person.household_id, year)
        parent_ids = {person.mother_id, person.father_id} - {None}
        for member in members:
            if member.id in parent_ids:
                return True
        return False

    def _process_marriages(self, year: int) -> None:
        """結婚処理：独身成人同士のマッチング"""
        if not self.use_households:
            return

        alive = self._get_alive_people(year)

        # 独身成人を抽出
        eligible_males = [
            p for p in alive
            if p.gender == "male" and p.is_adult(year) and p.spouse_id is None
        ]
        eligible_females = [
            p for p in alive
            if p.gender == "female" and p.is_adult(year) and p.spouse_id is None
        ]

        # シャッフル
        self.rng.shuffle(eligible_males)
        self.rng.shuffle(eligible_females)

        for male in eligible_males:
            if not eligible_females:
                break

            age = male.get_age(year)
            marriage_prob = self._get_marriage_probability(age, "male")

            if self.rng.random() < marriage_prob:
                # 年齢が近いパートナーを探す
                for i, female in enumerate(eligible_females):
                    female_age = female.get_age(year)
                    age_diff = abs(age - female_age)

                    # 年齢差10歳以内を優先
                    if age_diff <= 10:
                        self._form_partnership(male, female, year)
                        eligible_females.pop(i)
                        break

    def _form_partnership(self, person1: Person, person2: Person, year: int) -> None:
        """カップルを形成し、新世帯を作成"""
        old_household1_id = person1.household_id
        old_household2_id = person2.household_id

        # 配偶者関係を設定
        person1.spouse_id = person2.id
        person2.spouse_id = person1.id

        # 空き建物を探す
        building = None
        if self.use_buildings:
            building = self._get_available_building(year)
            if building is None:
                # 空きがなければ新しい建物を建設
                building_type = self._select_building_type()
                zone = self._get_zone_for_building_type(building_type)
                building = self._create_building(building_type, year, zone)

        # 新世帯を作成
        new_household = self._create_household(created_year=year, building=building)
        new_household.household_type = HouseholdType.COUPLE

        # 両者を新世帯に移動
        self._move_person_to_household(person1, new_household, "parent1")
        self._move_person_to_household(person2, new_household, "parent2")

        # 旧世帯の状態をチェック
        self._check_household_status(old_household1_id, year)
        if old_household2_id != old_household1_id:
            self._check_household_status(old_household2_id, year)

    def _process_births(self, year: int) -> None:
        """出生処理"""
        alive = self._get_alive_people(year)

        if self.use_households:
            self._process_births_household(year, alive)
        else:
            self._process_births_simple(year, alive)

    def _process_births_simple(self, year: int, alive: List[Person]) -> None:
        """従来の出生処理（世帯なし）"""
        alive_count = len(alive)
        expected_births = alive_count * self.birth_rate
        num_births = int(expected_births)
        if self.rng.random() < (expected_births - num_births):
            num_births += 1

        for _ in range(num_births):
            self._create_person(birth_year=year + 1)

    def _process_births_household(self, year: int, alive: List[Person]) -> None:
        """世帯ベースの出生処理"""
        # 出産可能年齢の女性で配偶者がいる人を抽出
        potential_mothers = [
            p for p in alive
            if p.gender == "female"
            and p.is_childbearing_age(year)
            and p.spouse_id is not None
        ]

        for mother in potential_mothers:
            age = mother.get_age(year)
            fertility_rate = self._get_fertility_rate(age)

            if self.rng.random() < fertility_rate:
                father = self._get_person_by_id(mother.spouse_id)
                if father and father.is_alive(year):
                    self._create_child(mother, father, year)

    def _create_child(self, mother: Person, father: Person, year: int) -> Person:
        """子供を作成し、母親の世帯に追加"""
        household = self._get_household_by_id(mother.household_id)

        if not household:
            # 世帯がない場合は新規作成
            household = self._create_household(created_year=year)
            household.household_type = HouseholdType.NUCLEAR
            self._move_person_to_household(mother, household, "parent1")
            self._move_person_to_household(father, household, "parent2")

        # 既存の子供数を取得
        child_count = self._count_children_in_household(household.id, year)

        # 子供を作成
        child = self._create_person(
            birth_year=year + 1,
            household=household,
            role="child",
            child_index=child_count
        )
        child.mother_id = mother.id
        child.father_id = father.id

        # 世帯タイプを更新
        if household.household_type == HouseholdType.COUPLE:
            household.household_type = HouseholdType.NUCLEAR

        return child

    def _process_independence(self, year: int) -> None:
        """成人した子供の独立処理"""
        if not self.use_households:
            return

        alive = self._get_alive_people(year)

        for person in alive:
            # 成人で未婚で親と同居している場合
            if not person.is_adult(year):
                continue
            if person.spouse_id is not None:
                continue
            if not self._is_living_with_parents(person, year):
                continue

            age = person.get_age(year)

            # 年齢に応じた独立確率
            if age >= INDEPENDENCE_AGE_MIN:
                age_factor = min(1.0, (age - 18) / 12)  # 30歳で最大
                independence_prob = INDEPENDENCE_RATE * (1 + age_factor)

                if self.rng.random() < independence_prob:
                    self._move_out_person(person, year)

    def _move_out_person(self, person: Person, year: int) -> None:
        """人を独立させて新しい1人世帯を作成"""
        old_household_id = person.household_id

        # 空き建物を探す
        building = None
        if self.use_buildings:
            building = self._get_available_building(year)
            if building is None:
                # 空きがなければ新しい建物を建設
                building_type = self._select_building_type()
                zone = self._get_zone_for_building_type(building_type)
                building = self._create_building(building_type, year, zone)

        # 新しい1人世帯を作成
        new_household = self._create_household(created_year=year, building=building)
        new_household.household_type = HouseholdType.SINGLE

        self._move_person_to_household(person, new_household, "single")

        # 旧世帯の状態をチェック
        self._check_household_status(old_household_id, year)

    def _check_household_status(self, household_id: Optional[int], year: int) -> None:
        """世帯の状態を確認し、必要に応じて更新"""
        if household_id is None:
            return

        household = self._get_household_by_id(household_id)
        if not household or not household.is_active(year):
            return

        members = self._get_household_members(household_id, year)

        if not members:
            # メンバーがいない場合は解散
            household.dissolved_year = year
            return

        # 世帯タイプを更新
        adults = [m for m in members if m.is_adult(year)]
        children = [m for m in members if not m.is_adult(year)]

        if len(members) == 1:
            household.household_type = HouseholdType.SINGLE
        elif len(adults) == 2:
            # 配偶者同士か確認
            if adults[0].spouse_id == adults[1].id:
                if children:
                    household.household_type = HouseholdType.NUCLEAR
                else:
                    household.household_type = HouseholdType.COUPLE
            else:
                if children:
                    household.household_type = HouseholdType.NUCLEAR
        elif len(adults) == 1 and children:
            household.household_type = HouseholdType.SINGLE_PARENT

    def _process_deaths(self, year: int) -> None:
        """死亡処理（世帯更新含む）"""
        alive = self._get_alive_people(year)
        households_to_check = set()

        for person in alive:
            age = year - person.birth_year

            if self.use_life_table:
                mortality_rate = get_mortality_rate(age, person.gender)
            else:
                mortality_rate = self.death_rate

            if self.rng.random() < mortality_rate:
                person.death_year = year + 1

                if self.use_households:
                    households_to_check.add(person.household_id)

                    # 配偶者を未亡人にする
                    if person.spouse_id is not None:
                        spouse = self._get_person_by_id(person.spouse_id)
                        if spouse and spouse.is_alive(year):
                            spouse.spouse_id = None

        # 影響を受けた世帯の状態をチェック
        for household_id in households_to_check:
            self._check_household_status(household_id, year + 1)

    def _get_habitable_buildings(self, year: int) -> List[Building]:
        """指定年に居住可能な建物のリストを取得"""
        return [b for b in self.buildings if b.is_habitable(year)]

    def _relocate_household(self, household: Household, new_building: Building,
                             year: int) -> None:
        """世帯を新しい建物に移住させる"""
        household.building_id = new_building.id
        household.x = new_building.x
        household.y = new_building.y

        # 世帯メンバーの位置も更新
        members = self._get_household_members(household.id, year)
        for member in members:
            member.x = new_building.x
            member.y = new_building.y

    def _handle_building_expiration(self, building: Building, year: int) -> None:
        """建物の耐用年数切れを処理（住民の移住）"""
        # この建物に住んでいる世帯を取得
        affected_households = [
            h for h in self.households
            if h.building_id == building.id and h.is_active(year)
        ]

        for household in affected_households:
            # 空き建物を探す（同タイプ優先）
            new_building = self._get_available_building(year, building.building_type)

            if new_building is None:
                # 空きがなければ新しい建物を建設
                zone = self._get_zone_for_building_type(building.building_type)
                new_building = self._create_building(building.building_type, year, zone)

            # 移住
            self._relocate_household(household, new_building, year)

        # 古い建物を解体マーク
        building.demolished_year = year

        # 同じゾーンに新しい建物を建設（建て替え）
        zone = None
        if building.zone_id is not None:
            for z in self.zones:
                if z.id == building.zone_id:
                    zone = z
                    break
        self._create_building(building.building_type, year, zone)

    def _process_building_expiration(self, year: int) -> None:
        """耐用年数が切れた建物を処理"""
        if not self.use_buildings:
            return

        # 今年耐用年数が切れる建物を取得
        expiring_buildings = [
            b for b in self.buildings
            if b.demolished_year is None and b.get_expiration_year() == year
        ]

        for building in expiring_buildings:
            self._handle_building_expiration(building, year)

    def run(self, years: int) -> list[dict]:
        """シミュレーション実行"""
        self.initialize()
        results = []

        for year in range(years + 1):
            alive = self._get_alive_people(year)

            # 人のデータを作成（世帯オフセットを含む位置）
            if self.use_households:
                people_data = [
                    (p.id, p.x + p.household_offset_x, p.y + p.household_offset_y,
                     p.birth_year, p.gender, p.household_id)
                    for p in alive
                ]
                households = self._get_active_households(year)
                household_count = len(households)
                avg_household_size = len(alive) / max(1, household_count)
            else:
                people_data = [
                    (p.id, p.x, p.y, p.birth_year, p.gender, None)
                    for p in alive
                ]
                household_count = 0
                avg_household_size = 0

            # 建物データを作成
            if self.use_buildings:
                habitable = self._get_habitable_buildings(year)
                buildings_data = [
                    (b.id, b.x, b.y, b.building_type.value, b.capacity,
                     b.built_year, b.years_remaining(year), b.zone_id)
                    for b in habitable
                ]
                detached_count = sum(1 for b in habitable if b.building_type == BuildingType.DETACHED)
                apartment_count = sum(1 for b in habitable if b.building_type == BuildingType.APARTMENT)
            else:
                buildings_data = []
                detached_count = 0
                apartment_count = 0

            # ゾーンデータ
            zones_data = [
                (z.id, z.zone_type.value, z.x_min, z.x_max, z.y_min, z.y_max)
                for z in self.zones
            ]

            results.append({
                "year": year,
                "population": len(alive),
                "people": people_data,
                "household_count": household_count,
                "avg_household_size": avg_household_size,
                "buildings": buildings_data,
                "detached_count": detached_count,
                "apartment_count": apartment_count,
                "zones": zones_data,
            })

            if year < years:
                self._process_deaths(year)
                if self.use_households:
                    self._process_marriages(year)
                self._process_births(year)
                if self.use_households:
                    self._process_independence(year)
                if self.use_buildings:
                    self._process_building_expiration(year + 1)

        return results
