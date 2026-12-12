try:
    import pyodbc
except ImportError:  # imagem Docker usa só Postgres
    pyodbc = None
try:
    import mysql.connector as mysql
except ImportError:
    mysql = None
from datetime import datetime
import socket 
try:
    from pymongo import MongoClient
except ImportError:
    MongoClient = None
import platform
# from config.models import Postgree
from config.sqlDriverODBC.models import Postgree
from typing import List
import psycopg
from psycopg import sql as pgsql
from psycopg.conninfo import make_conninfo


class SqlServer():
    def __init__(self, server, database,user, password) -> None:
        self._server = server
        self._database = database
        self._username = user
        self._password = password        
        self.__cursor = None
        self._portNumber = '1433'
        # self._connectionString = f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={self._server},{self.__portNumber};DATABASE={self._database};UID={self._username};PWD={self._password}'
        # Descobre o SO
        sistema = platform.system().lower()

        if sistema == 'windows':
            driver = "SQL Server"
            self._connectionString = (
                f"DRIVER={{{driver}}};"
                f"SERVER={self._server},{self._portNumber};"
                f"DATABASE={self._database};"
                f"UID={self._username};"
                f"PWD={self._password};"
            )
        else:
            # Linux (ou outros)
            driver = "ODBC Driver 18 for SQL Server"
            self._connectionString = (
                f"DRIVER={{{driver}}};"
                f"SERVER={self._server},{self._portNumber};"
                f"DATABASE={self._database};"
                f"UID={self._username};"
                f"PWD={self._password};"
                "Encrypt=no;"
                "TrustServerCertificate=yes;"
            )

        # Dicionário de erros conhecidos
        self.__errorsSqlServer = {
            '08001': 'Connection failure',
            '08004': 'Server rejected the connection',
            '08S01': 'Communication link failure',
            '23000': 'Integrity constraint violation (foreign key, unique constraint, etc.)',
            '42000': 'Syntax error or access violation',
            '42S01': 'Table already exists',
            '42S02': 'Table or view not found',
            '42S22': 'Column not found',
            'HY000': 'General error (catch-all for errors not covered by other codes)',
            '28000': 'Invalid authorization specification (e.g., wrong username or password)',
            'HY001': 'Memory allocation error',
            '22001': 'String data, right-truncated (trying to insert too long value)',
            '22003': 'Numeric value out of range',
            '22007': 'Invalid datetime format',
            '40001': 'Serialization failure (deadlock)',
            'S0002': 'Table or view not found (SQL Server specific)',
            'S1000': 'General error (non-specific error, may vary between drivers)',
        }
    #### FORMA DE PARAMETRIZAÇÃO DESCONTINUADA ########
    # def setServer(self, server):
        
    #     self.__server = server

    # def setUser(self, user):aa
    #     self.__username = user

    # def setDatabase(self, database):
    #     self.__database = database
    
    # def setPassword(self, password):
    #     self.__password = password

    def setCommand(self, command):
        self.__command = command 
    ### FORMA DE PARAMETRIZAÇÃO DESCONTINUADA ########

  
        

    def get_validation(self):
        comand = self.__command
        conn = pyodbc.connect(self._connectionString)
        try:
            cursor = conn.cursor()
            cursor.execute(comand)
            usuario = cursor.fetchall()
            if usuario:
                return True
            else:
                return False
        finally:
            cursor.close()
            conn.close()



    def stringPBS(self):
        ''' analisr o que ainda vai mudar dentro dessa função. '''
        command = self.__command
        conn = pyodbc.connect(self._connectionString)
        # self.__conexao = pyodbc.connect(self._connectionString)
        try: 

            cursor = conn.cursor()
            cursor.execute(command)
            resultado = cursor.fetchall()
            return resultado
        finally:
            cursor.close()
            conn.close()

    

    def stringPBSDicionario(self):
 
        command = self.__command
        conn = pyodbc.connect(self._connectionString)
        try:
            cursor = conn.cursor()
            cursor.execute(command)
            colunas = [col[0] for col in cursor.description]
            resultado = [dict(zip(colunas, linha)) for linha in cursor.fetchall()]
            return resultado
        except Exception as e:
            raise e
        finally:
            cursor.close()
            conn.close()



    def insertPBS(self):
        command = self.__command
        conn = pyodbc.connect(self._connectionString, timeout=30)
        try:
            cursor = conn.cursor()
            cursor.execute('SET LOCK_TIMEOUT 1500')
            cursor.execute(command)
            cursor.commit()
        finally:
            cursor.close()
            conn.close()


    def insertPBSFixed(self):
        command = self.__command
        conn = pyodbc.connect(self._connectionString)
        
        try:
            cursor = conn.cursor()
            cursor.execute(command)

            try:
                result = cursor.fetchall()
            except pyodbc.ProgrammingError:
                result = None  # não tem resultado (ex: INSERT / PROCEDURE sem SELECT)

            conn.commit()

            return result

        finally:
            cursor.close()
            conn.close()

    

    def insertPBSReturn(self):
        command = self.__command
        conn = pyodbc.connect(self._connectionString)
        try:
            cursor = conn.cursor()
            cursor.execute(command)
            row = cursor.fetchone()
            cursor.commit()
            if row:
                return str(row[0])
            else:
                return None
        except Exception as e:
            print(e)
            return None

        finally:
            cursor.close()
            conn.close()
    
    def ifExistTable (self, nameTable:str):
        self.__conexao = pyodbc.connect(self._connectionString)
        comand = f"select name from sys.tables where name = '{nameTable}'"
        if comand == None:
            return False
        else:
            return True
   

    def createTable(self, nameTable:str, primaryKey):
        self.__conexao = pyodbc.connect(self._connectionString)
        cursor = self.__conexao.cursor()
        
        try:
            cursor.execute(f'CREATE TABLE {nameTable} ({primaryKey} INT IDENTITY(1,1) PRIMARY KEY)')
            cursor.commit()
            cursor.close()
            return {'message':'success'}
        except pyodbc.ProgrammingError as e:
            # check 'SQLServer Erros Dic' at the constructor
            codigoError = e.args[0]
            dicionario = self.__errorsSqlServer[codigoError]
            return {'message':'error', 'info': dicionario}  
            
    
    def addColumnTable(self, nameTable:str , column:str , type:str, size):
        if size == "":
            tamanho = ""
        else:
            tamanho = size
        self.__conexao = pyodbc.connect(self._connectionString)
        cursor = self.__conexao.cursor()
        self.__command = F"""
        ALTER TABLE {nameTable} ADD COLUMN {column} {tamanho} NULL 
                        """
        try:

            cursor.execute(self.__command)
            cursor.commit()
            cursor.close()
            return {
                'status':'success',
                'message':'query was executed'
            }
        except Exception as e:
            return {
                'status':'error',
                'message':f'{e}'
            }


class MysqlServer():

    def __init__(self) -> None:
        self.__username = None
        self.__password = None
        self.__server = None
        self.__database =None
        self.__command= None
        
        
    def setServer(self, server):
        self.__server = server

    def setUser(self, usuario):
        self.__username = usuario
    
    def setPassword(self, password):
        self.__password = password
    
    def setDatabase(self, database):
        self.__database = database 
    
    def setCommand(self, command):
        self.__command=command


    def stringGLPI(self):
        conexao = mysql.connect(host=f'{self.__server}', database=f'{self.__database}',user=f'{self.__username}', password=f'{self.__password}')
        cursor = conexao.cursor()
        cursor.execute(self.__command)
        retorno = cursor.fetchall()
        if retorno:
            retornoBanco = retorno[0][0]
            return retornoBanco 
        else:
            return False


class Mongo:
    def __init__(self, serverMongo:str):
        self._client = MongoClient(serverMongo)
        self._database = None
        self._collection = None

    
    def set_database(self, database):
        self._database = database
    

    def set_collection(self, collection):
        self._collection = collection


    def insert_doc(self, doc):
        db = self._client[self._database]
        collection = db[self._collection]
        try:
            insert  = collection.insert_one(doc)
            return {
                'status':'sucess',
                'message':'Conteúdo inserido com sucesso no Mongo DB'
            }
        except Exception as e:
            return {
                'status':'error',
                'message':e
            }


    def json_search(self, params):
        db = self._client[self._database]
        col = db[self._collection]
        result = col.find(params)
        return result


    def json_consult(self):
        db = self._client[self._database]
        col = db[self._collection]
        result = col.find()
        return result    
        




class Postgres:
    '''
    Espelho da classe SqlServer para PostgreSQL (psycopg 3).
    Mesma interface: setCommand / stringPBS / stringPBSDicionario / insertPBS /
    insertPBSFixed / insertPBSReturn / get_validation / ifExistTable / createTable / addColumnTable.

    Diferenças propositais em relação ao SqlServer:
      - setCommand aceita parâmetros opcionais (placeholders %s ou %(nome)s), evitando
        montar SQL por concatenação/escape manual.
      - stringPBSDicionario devolve as chaves em MAIÚSCULAS (o Postgres converte nomes sem
        aspas para minúsculas; o código da API sempre leu as colunas em maiúsculas, como o
        SQL Server devolvia).
    '''
    def __init__(self, server_ini: Postgree):
        self._server = server_ini.DB_SERV
        self._database = server_ini.DB_DATA
        self._user = server_ini.DB_USER
        self._password = server_ini.DB_PASS
        self._port = server_ini.DB_PORT or 5432

        self.__command = None
        self.__params = None

        # make_conninfo escapa corretamente senhas com espaço, aspas, '@', etc.
        self._connectionString = make_conninfo(
            host=self._server,
            port=self._port,
            dbname=self._database,
            user=self._user,
            password=self._password,
            connect_timeout=10,
        )

        # Dicionário de erros conhecidos (SQLSTATE do PostgreSQL)
        self.__errorsPostgres = {
            '08001': 'Connection failure',
            '08006': 'Connection failure (connection lost)',
            '28P01': 'Invalid password',
            '28000': 'Invalid authorization specification',
            '23000': 'Integrity constraint violation',
            '23502': 'NOT NULL violation',
            '23503': 'Foreign key violation',
            '23505': 'Unique constraint violation',
            '23514': 'Check constraint violation',
            '42601': 'Syntax error',
            '42501': 'Insufficient privilege',
            '42P01': 'Table or view not found',
            '42703': 'Column not found',
            '42P07': 'Table already exists',
            '42701': 'Column already exists',
            '22001': 'String data, right-truncated (value too long)',
            '22003': 'Numeric value out of range',
            '22007': 'Invalid datetime format',
            '40001': 'Serialization failure',
            '40P01': 'Deadlock detected',
            '55P03': 'Lock not available (lock timeout)',
        }

    ### compatibilidade com a interface antiga desta classe ###
    def _set_command(self, command):
        self.setCommand(command)

    def setCommand(self, command, params=None):
        '''define o SQL e (opcional) os parâmetros: tupla/lista para %s ou dict para %(nome)s'''
        self.__command = command
        self.__params = params

    def _get_connection(self):
        return psycopg.connect(self._connectionString)

    @staticmethod
    def _colunas(cursor) -> List[str]:
        '''nomes das colunas em MAIÚSCULAS (igual ao retorno do SQL Server nas queries do projeto)'''
        return [col.name.upper() for col in cursor.description]

    def get_validation(self):
        with self._get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(self.__command, self.__params)
                return bool(cursor.fetchall())

    def stringPBS(self):
        '''SELECT -> lista de tuplas'''
        with self._get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(self.__command, self.__params)
                return cursor.fetchall()

    def stringPBSDicionario(self):
        '''SELECT -> lista de dicionários {COLUNA: valor}'''
        with self._get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(self.__command, self.__params)
                colunas = self._colunas(cursor)
                return [dict(zip(colunas, linha)) for linha in cursor.fetchall()]

    def insertPBS(self):
        '''INSERT/UPDATE/DELETE com commit. lock_timeout de 1500ms (equivale ao SET LOCK_TIMEOUT 1500
        do SQL Server): havendo bloqueio, levanta psycopg.errors.LockNotAvailable -> TRATAR no chamador.'''
        with self._get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('SET lock_timeout = 1500')
                cursor.execute(self.__command, self.__params)
            conn.commit()

    def insertPBSFixed(self):
        '''executa, commita e devolve as linhas (ex.: INSERT ... RETURNING); None se não houver resultado'''
        with self._get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(self.__command, self.__params)
                result = cursor.fetchall() if cursor.description else None
            conn.commit()
            return result

    def insertPBSReturn(self):
        '''executa, commita e devolve (str) a 1ª coluna da 1ª linha (ex.: INSERT ... RETURNING id)'''
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(self.__command, self.__params)
                    row = cursor.fetchone() if cursor.description else None
                conn.commit()
                return str(row[0]) if row else None
        except Exception as e:
            print(e)
            return None

    def ifExistTable(self, nameTable: str):
        with self._get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    'SELECT 1 FROM information_schema.tables '
                    'WHERE table_schema = current_schema() AND lower(table_name) = lower(%s)',
                    (nameTable,)
                )
                return cursor.fetchone() is not None

    def createTable(self, nameTable: str, primaryKey):
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        pgsql.SQL('CREATE TABLE {} ({} INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY)').format(
                            pgsql.Identifier(nameTable), pgsql.Identifier(primaryKey))
                    )
                conn.commit()
            return {'message': 'success'}
        except psycopg.Error as e:
            codigo = e.sqlstate or ''
            return {'message': 'error', 'info': self.__errorsPostgres.get(codigo, f'{e}')}

    def addColumnTable(self, nameTable: str, column: str, type: str, size):
        '''ALTER TABLE ... ADD COLUMN IF NOT EXISTS coluna tipo[(tamanho)] NULL'''
        tipo = f'{type}({size})' if size not in ('', None) else type
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        pgsql.SQL('ALTER TABLE {} ADD COLUMN IF NOT EXISTS {} ').format(
                            pgsql.Identifier(nameTable), pgsql.Identifier(column))
                        + pgsql.SQL(tipo) + pgsql.SQL(' NULL')
                    )
                conn.commit()
            return {'status': 'success', 'message': 'query was executed'}
        except Exception as e:
            return {'status': 'error', 'message': f'{e}'}

    ### nomes usados na versão anterior desta classe (mantidos por compatibilidade) ###
    def db_select(self) -> List[tuple]:
        return self.stringPBS()

    def db_select_dicionario(self) -> List[dict]:
        return self.stringPBSDicionario()

    def db_insert(self) -> bool:
        try:
            self.insertPBS()
            return True
        except Exception:
            return False
