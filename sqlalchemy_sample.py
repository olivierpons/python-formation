from sqlalchemy import String, create_engine, text, select, Table, Column, Integer, ForeignKey
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, Session, relationship
)

engine = create_engine("sqlite:///recipes.db", echo=True)


class Base(DeclarativeBase):
    pass

class Unit(Base):
    __tablename__ = "unit"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    def __repr__(self):
        return f"Unit(id={self.id!r}, name={self.name!r})"

class Ingredient(Base):
    __tablename__ = "ingredient"
    id: Mapped[int] = mapped_column(primary_key=True)
    name_singular: Mapped[str] = mapped_column(String(100))
    name_plural: Mapped[str] = mapped_column(String(100))
    def __repr__(self):
        return f"Ingredient(id={self.id!r}, "\
            f"name={self.name_singular!r})"

tag_recipe = Table(
    "tag_recipe",
    Base.metadata,
    Column("tag", Integer, ForeignKey("tag.id"),
        primary_key=True),
    Column("recipe", Integer, ForeignKey("recipe.id"),
        primary_key=True),
)

class Tag(Base):
    __tablename__ = "tag"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    recipes: Mapped[list["Recipe"]] = relationship(
        secondary=tag_recipe, back_populates="tags"
    )
    def __repr__(self):
        return f"Tag(id={self.id!r}, name={self.name!r})"

class Recipe(Base):
    __tablename__ = "recipe"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    summary: Mapped[str | None] = mapped_column(String(500))
    content: Mapped[str | None] = mapped_column(
        String(2000)
    )
    # Many-to-Many simple (tags)
    tags: Mapped[list["Tag"]] = relationship(
        secondary=tag_recipe, back_populates="recipes"
    )
    # Association Object (ingrédients avec quantités)
    ingredient_lines: Mapped[list["RecipeIngredientUnit"]] \
        = relationship(
            back_populates="recipe",
            cascade="all, delete-orphan",
        )

class RecipeIngredientUnit(Base):
    __tablename__ = "recipe_ingredient_unit"
    # Clé primaire composée (3 colonnes)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipe.id"), primary_key=True)
    ingredient_id: Mapped[int] = mapped_column(
        ForeignKey("ingredient.id"), primary_key=True)
    unit_id: Mapped[int] = mapped_column(
        ForeignKey("unit.id"), primary_key=True)
    # Données propres à l'association
    value: Mapped[float]
    unit_is_displayed: Mapped[bool] = mapped_column(
        default=True)
    # Relations vers les 3 tables liées
    recipe: Mapped["Recipe"] = relationship(
        back_populates="ingredient_lines")
    ingredient: Mapped["Ingredient"] = relationship()
    unit: Mapped["Unit"] = relationship()
    def __repr__(self):
        return (f"RIU(value={self.value}, ingredient={self.ingredient_id})")

with Session(engine) as session:
    # Récupérer les unités et ingrédients
    g = session.execute(
        select(Unit).where(Unit.name == "g")).scalars().first()
    piece = session.execute(
        select(Unit).where(Unit.name == "pièce")).scalars().first()
    ml = session.execute(
        select(Unit).where(Unit.name == "ml")).scalars().first()
    oeuf = session.execute(
        select(Ingredient).where(
            Ingredient.name_singular == "oeuf")).scalars().first()
    farine = session.execute(
        select(Ingredient).where(
            Ingredient.name_singular == "farine")).scalars().first()
    lait = session.execute(
        select(Ingredient).where(
            Ingredient.name_singular == "lait")).scalars().first()
    # Créer la recette
    crepes = Recipe(
        title="Crêpes bretonnes",
        summary="Crêpes fines et légères",
        content="Mélanger, laisser reposer 1h, cuire.",
    )
    # Ajouter les lignes d'ingrédients
    crepes.ingredient_lines.append(
        RecipeIngredientUnit(
            ingredient=oeuf, unit=piece,
            value=3, unit_is_displayed=False,
        )  # → "3 oeufs"
    )
    crepes.ingredient_lines.append(
        RecipeIngredientUnit(
            ingredient=farine, unit=g,
            value=250, unit_is_displayed=True,
        )  # → "250 g de farine"
    )
