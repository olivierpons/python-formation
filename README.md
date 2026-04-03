# SQLAlchemy — Association Object Pattern

A minimal example demonstrating two ways to handle **Many-to-Many** relationships in SQLAlchemy (v2 style, with `Mapped` and `mapped_column`).

## Context

We model a recipe app with the following entities:

| Entity | Description |
|---|---|
| `Recipe` | A cooking recipe (title, summary, content) |
| `Ingredient` | A raw ingredient (singular/plural names) |
| `Unit` | A unit of measurement (g, ml, pièce…) |
| `Tag` | A label to categorize recipes (dessert, rapide…) |

Two kinds of Many-to-Many relationships arise:

- **Recipe ↔ Tag** — a recipe can have many tags and vice versa. The link carries **no extra data**.
- **Recipe ↔ Ingredient** — a recipe uses many ingredients, but each link carries **additional data**: quantity (`value`), unit, and whether the unit should be displayed.

## Patterns Used

### 1. Simple Many-to-Many (Recipe ↔ Tag)

When the join table holds nothing but two foreign keys, SQLAlchemy only needs a bare `Table` object — no Python class:

```python
tag_recipe = Table(
    "tag_recipe",
    Base.metadata,
    Column("tag", Integer, ForeignKey("tag.id"), primary_key=True),
    Column("recipe", Integer, ForeignKey("recipe.id"), primary_key=True),
)
```

Both sides reference it via `secondary`:

```python
class Recipe(Base):
    tags: Mapped[list["Tag"]] = relationship(
        secondary=tag_recipe, back_populates="recipes"
    )

class Tag(Base):
    recipes: Mapped[list["Recipe"]] = relationship(
        secondary=tag_recipe, back_populates="tags"
    )
```

### 2. Association Object (Recipe ↔ Ingredient)

When the join table carries extra columns, we promote it to a full ORM class:

```python
class RecipeIngredientUnit(Base):
    __tablename__ = "recipe_ingredient_unit"

    recipe_id:     Mapped[int]   = mapped_column(ForeignKey("recipe.id"), primary_key=True)
    ingredient_id: Mapped[int]   = mapped_column(ForeignKey("ingredient.id"), primary_key=True)
    unit_id:       Mapped[int]   = mapped_column(ForeignKey("unit.id"))

    value:             Mapped[float]
    unit_is_displayed: Mapped[bool]

    recipe:     Mapped["Recipe"]     = relationship(back_populates="ingredient_lines")
    ingredient: Mapped["Ingredient"] = relationship()
    unit:       Mapped["Unit"]       = relationship()
```

The `Recipe` side uses a standard `relationship` (no `secondary`):

```python
class Recipe(Base):
    ingredient_lines: Mapped[list["RecipeIngredientUnit"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
    )
```

## Quick Comparison

| | Simple Many-to-Many | Association Object |
|---|---|---|
| **Use case** | Link carries no extra data | Link carries extra columns |
| **Python representation** | Bare `Table(...)` | Full class inheriting `Base` |
| **Relationship keyword** | `secondary=table` | Standard `relationship()` |
| **Example** | Recipe ↔ Tag | Recipe ↔ Ingredient + quantity/unit |

## Usage

### Prerequisites

```bash
pip install sqlalchemy
```

### Seed the database

Before running the main script, the database must contain at least the referenced `Unit` and `Ingredient` rows. You can seed them manually or with a setup script:

```python
with Session(engine) as session:
    session.add_all([
        Unit(name="g"),
        Unit(name="ml"),
        Unit(name="pièce"),
        Ingredient(name_singular="oeuf",   name_plural="oeufs"),
        Ingredient(name_singular="farine", name_plural="farines"),
        Ingredient(name_singular="lait",   name_plural="laits"),
    ])
    session.commit()
```

### Run

```bash
python recipe_example.py
```

The script will:

1. Look up existing units and ingredients from the database.
2. Create a new `Recipe` ("Crêpes bretonnes").
3. Attach ingredient lines with quantities via the Association Object.
4. Create and attach a `Tag` ("dessert") on the fly.
5. Persist everything in a single `session.commit()` — SQLAlchemy cascades all related inserts automatically.

### Expected result

After running, the database contains:

```
recipe:  "Crêpes bretonnes"
├── ingredient_lines:
│   ├── 3 oeufs          (unit_is_displayed=False → no unit shown)
│   ├── 250 g de farine  (unit_is_displayed=True)
│   └── 500 ml de lait   (unit_is_displayed=True)
└── tags:
    └── dessert
```

## References

- [SQLAlchemy docs — Basic Relationship Patterns](https://docs.sqlalchemy.org/en/20/orm/basic_relationships.html)
- [SQLAlchemy docs — Association Object](https://docs.sqlalchemy.org/en/20/orm/basic_relationships.html#association-object)
