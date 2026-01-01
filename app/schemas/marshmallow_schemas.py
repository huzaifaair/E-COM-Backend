from marshmallow import Schema, fields


class UserRegisterSchema(Schema):
    name = fields.Str(required=True, validate=lambda x: len(x.strip()) > 0)
    email = fields.Email(required=True)
    password = fields.Str(required=True, validate=lambda x: len(x) >= 6)
    role = fields.Str(validate=lambda x: x in ['SELLER', 'ADMIN'])


class UserLoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True)


class ProductCreateSchema(Schema):
    title = fields.Str(required=True, validate=lambda x: len(x.strip()) > 0)
    sku = fields.Str(required=True, validate=lambda x: len(x.strip()) > 0)
    category = fields.Str(required=True)
    cost_price = fields.Float(required=True, validate=lambda x: x > 0)
    current_price = fields.Float(required=True, validate=lambda x: x > 0)
    features = fields.Dict()
    image_url = fields.Str()


class ProductUpdateSchema(Schema):
    title = fields.Str(validate=lambda x: len(x.strip()) > 0)
    sku = fields.Str(validate=lambda x: len(x.strip()) > 0)
    category = fields.Str()
    cost_price = fields.Float(validate=lambda x: x > 0)
    current_price = fields.Float(validate=lambda x: x > 0)
    features = fields.Dict()
    image_url = fields.Str()


class PredictSchema(Schema):
    title = fields.Str(required=True)
    category = fields.Str(required=True)
    cost_price = fields.Float(required=True, validate=lambda x: x > 0)
    features = fields.Dict()


class PredictBatchSchema(Schema):
    products = fields.List(fields.Nested(PredictSchema), required=True,
    validate=lambda x: len(x) > 0 and len(x) <= 100)


class ProductPredictSchema(Schema):
    cost_price = fields.Float(validate=lambda x: x >= 0)
    delivery_charge = fields.Float(validate=lambda x: x >= 0)
    shipping_fee = fields.Float(validate=lambda x: x >= 0)