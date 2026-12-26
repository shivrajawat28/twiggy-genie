from typing import Literal
from pydantic import BaseModel, Field, field_validator, model_validator
import re

Diet = Literal['veg','jain','eggetarian','nonveg']
CITIES = {'Bengaluru':(12.9716,77.5946),'Mumbai':(19.076,72.8777),'Delhi':(28.6139,77.209),'Hyderabad':(17.385,78.4867),'Chennai':(13.0827,80.2707),'Pune':(18.5204,73.8567)}
ALLERGEN_ALIASES = {'peanuts':'peanut','groundnut':'peanut','groundnuts':'peanut','ground_nut':'peanut','ground_nuts':'peanut','peanut_oil':'peanut','milk':'dairy','lactose':'dairy','milk_products':'dairy','dairy_products':'dairy','eggs':'egg','tree_nuts':'tree_nut','cashew':'tree_nut','cashews':'tree_nut','almond':'tree_nut','almonds':'tree_nut','walnut':'tree_nut','walnuts':'tree_nut','pistachio':'tree_nut','pistachios':'tree_nut','treenuts':'tree_nut','treenut':'tree_nut','wheat':'gluten','soya':'soy','soybeans':'soy','soybean':'soy','prawn':'shellfish','prawns':'shellfish','shrimp':'shellfish','shrimps':'shellfish','crab':'shellfish','crabs':'shellfish','crustaceans':'shellfish','fish_fry':'fish'}
KNOWN_ALLERGENS={'peanut','tree_nut','dairy','egg','gluten','soy','shellfish','fish'}
def normalize_allergen(value: str) -> str:
    value=re.sub(r'[\s_-]+','_',value.strip().casefold())
    return ALLERGEN_ALIASES.get(value,value)
def normalize_allergens(values):
    result=set()
    for v in values:
        n=normalize_allergen(v)
        if n in ('nuts','nut','all_nuts','nut_allergy'):
            result.update(('peanut','tree_nut'))
        elif n:result.add(n)
    return result
class Profile(BaseModel):
    diet:Diet='nonveg'
    allergens:list[str]=Field(default_factory=list,max_length=30)
    city:str='Bengaluru'
    budget:int=Field(default=500,ge=1,le=100000)
    address:str=Field(default='',max_length=300)
    lat:float|None=Field(default=None,ge=-90,le=90,allow_inf_nan=False)
    lng:float|None=Field(default=None,ge=-180,le=180,allow_inf_nan=False)
    @field_validator('city')
    @classmethod
    def city_valid(cls,v):
        key={'bangalore':'Bengaluru','bombay':'Mumbai','new delhi':'Delhi','madras':'Chennai','poona':'Pune'}.get(v.strip().lower(),v.strip())
        value=next((c for c in CITIES if c.lower()==key.lower()),None)
        if not value: raise ValueError('Unsupported city')
        return value
    @field_validator('allergens')
    @classmethod
    def allergens_valid(cls,v):
        if any(len(x)>80 for x in v):raise ValueError('Allergen label too long')
        return sorted(normalize_allergens(v))
    @model_validator(mode='after')
    def coordinate_pair(self):
        if (self.lat is None)!=(self.lng is None):raise ValueError('Provide both latitude and longitude, or neither')
        return self
class Signup(BaseModel):
    email:str=Field(min_length=5,max_length=254)
    password:str=Field(min_length=8,max_length=128)
    profile:Profile=Field(default_factory=Profile)
class Login(BaseModel):
    email:str=Field(max_length=254)
    password:str=Field(max_length=128)
class Dish(BaseModel):
    id:str
    restaurant_id:str
    name:str
    veg_type:Literal['veg','egg','nonveg']
    jain_friendly:bool
    spice_level:int
    allergens:list[str]
    price:int
    prep_minutes:int
    rating:float
    eta_minutes:int
class Restaurant(BaseModel):
    id:str
    name:str
    city:str
    cuisine:str
    rating:float
    is_open:bool
    open_hours:str
    price_band:int
    distance_km:float
    matching_dishes:int
    min_price:int|None=None
    min_eta:int|None=None
class CartItem(BaseModel):
    dish:Dish
    quantity:int
    line_total:int
    restaurant_name:str
class Cart(BaseModel):
    items:list[CartItem]
    total:int
    subtotal:int
    delivery_fee:int=0
    budget:int
    version:int
    eta_minutes:int
    max_eta_minutes:int|None=None
class Preview(BaseModel):
    confirmation_id:str
    expires_at:float
    cart:Cart
    requires_extra_confirmation:bool
class HighValueChallenge(BaseModel):
    requires_extra_confirmation:bool
    total:int
    expires_at:float
    message:str
class OrderEvent(BaseModel):
    status:Literal['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED','CANCELLED']
    timestamp:float
class Order(BaseModel):
    order_id:str
    status:Literal['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED','CANCELLED']
    items:list[CartItem]
    total:int
    eta_minutes:int
    created_at:float
    address:str
    history:list[OrderEvent]
