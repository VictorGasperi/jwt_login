from typing import Optional
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from passlib.context import CryptContext

'''
    SECRET_KEY -> Chave utilizada para criar e validar o token. Deve ser mantida apenas no lado do servidor
    em aplicações produtivas
    ALGORITHM -> Assinatura do JWT. HS256 = HMAC + SHA-256
    ACCESS_TOKEN_EXPIRE_MINUTES -> TTL do access token
'''

SECRET_KEY = "dfb5eff1c5253ed2b6e38d86fc2dd51606b93fe3fb9255cf44284eef27965d67" # openssl rand -hex 32
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

fake_db = {
    "victor": {
        "username": "victor",
        "full_name": "Victor Gasperi",
        "email": "email@email.com",
        "hashed_password": "$2b$12$06a62szmbnsdzGk7pNIZYOR3Eqse2O.UDqL0J9VhaAW90Ftx3bKCW",
        "disabled": False
    }
}

class Token(BaseModel):
    '''
    É o que a rota /token, após a autenticação, devolve
    '''
    access_token: str
    token_type: str

class TokenData(BaseModel): 
    '''
    Dados contidos no JWT, ao decodificá-lo. Nesse caso, contém somente o username, caracterizado pelo sub
    '''
    username: Optional[str] = None

class User(BaseModel):
    '''
        Modelo externo, exposto pela API. É EXTERNO, portanto não contém a salted hash da senha.
        Pode ser conferido pela rota /users/me
    '''
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    disabled: Optional[bool] = None

class UserInDB(User): 
    '''
        Modelo interno, contido no banco de dados. É INTERNO, portanto conteém a salted hash da senha do usuário.
        Note que ele herda de user, portanto ele apenas incrementa ao modelo a senha.
        Pode ser conferido pela rota /users/me/items
    '''
    hashed_password: str

'''
    Contexto do passlib, utiliza o bcrypt como algoritmo de hash. O passlib é um facilitador de hashing, que define um contexto único e que pode ser utilizado em várias partes, apenas utilizando o mesmo objeto.
'''
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

'''
    Define o fluxo de segurança OAuth2 como Password
'''
oauth_2_scheme = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI()


def verify_password(plain_password: str, hashed_password: str):
    '''
        Utiliza o contexto definido para o hash para validar as senhas
    '''
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(plain_password):
    '''
        Utiliza o contexto definido para o hash para gerar o hash da senha
    '''
    return pwd_context.hash(plain_password)

def get_user(db, username: str):
    '''
        Fornecidos um DB e um username, retorna o usuário contido na base (UserInDB)
    '''
    if username in db:
        user_data = db[username]
        return UserInDB(**user_data) ## ** quebra o objeto, passando todos os argumentos dentro de user_data, para o modelo UserInDB, criando um objeto UserInDB
    
def authenticate_user(db, username: str, password: str):
    '''
        Fornecidos um DB, um username e uma password, verifica se o usuário existe na base
        e se a senha fornecida é igual a salva no banco de dados
    '''
    user = get_user(db, username)
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    
    return user

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    '''
        A partir de um payload (data) e um tempo de expiracao (expires_delta), retorna
        o token JWT assinado com a SECRET_KEY e o ALGORITMO escolhido.
        No caso abaixo, apenas incrementa o que vier de data com o tempo de expiração, e gera o token.
    '''
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)

    to_encode.update(
        {
            "exp": expire
        }
    )
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth_2_scheme)):
    '''
        Principal método para fornecer dados do usuário. Pega o JWT fornecido na solicitação através do fluxo OAuth2
        escolhido (Password) e decodifica as informações. A partir do campo sub do token, extrai o username, valida 
        se existe no banco de dados. Se existir, retorna o usuário (nesse caso, UserInDB)
    '''
    credential_exception = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials", headers={"WWW-Authenticate": "Bearer"})

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credential_exception
        
        token_data = TokenData(username=username)

    except JWTError:
        raise credential_exception
    
    user = get_user(fake_db, username=token_data.username)
    if user is None:
        raise credential_exception
    
    return user

async def get_current_active_user(current_user: UserInDB = Depends(get_current_user)):
    '''
        Verifica se o usuário retornado do get_current_user está ativo.
    '''
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    '''
        Rota para conseguir o access_token. Chama o método de autenticação para verificar 
        username e password. Sendo validados, cria o JWT com o username em sub e o TTL em exp.
        Além disso, identifica o tipo do token como bearer.
    '''
    user = authenticate_user(fake_db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password", headers={"WWW-Authenticate": "Bearer"})
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": user.username}, expires_delta=access_token_expires)
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/users/me", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    '''
        Rota que retorna o modelo User, a partir do token
    '''
    return current_user

@app.get("/users/me/items")
async def read_own_items(current_user: User = Depends(get_current_active_user)):
    '''
        Rota que retorna o modelo UserInDB, a partir do token
    '''
    return [{"item_id": 1, "owner": current_user}]
