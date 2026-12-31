# DEFAULT APP VALUES
    
    # Value used for wait.until
WAIT_TIME = 10
    # Value used to wait for synchronization (10 Minutes)
SYNC_TIME = 600

    # GUI Style
VERSION = "v1.4.2"
GUI_TITLE = f'Zapline - {VERSION}'
GUI_THEME = 'solar'

    # Path
SHEET_PATH = 'sheet.xlsx'
ICON_PATH = 'zapline.ico'

    # Remote Selectors (GitHub Raw / Gist URL for selectors.json)
REMOTE_SELECTORS_URL = 'https://gist.githubusercontent.com/akilaoncloud/977de50d5cb81a4e6e7e76abb2a5ab0f/raw/6a013dc4f0c93c0686544168d10447444647aca1/selectors.json'
SELECTORS_TIMEOUT = 3 # Fast network timeout in seconds

    # Media Types
IMAGE_TYPES = '*.xbm *.tif *.jfif *.jfif *.pjp *.apng *.jpe *.jpeg *.heif *.ico *.tiff *.webp *.svgz *.jpg *.heic *.gif *.svg *.png *.bmp *.pjpeg *.avif'
VIDEO_TYPES = '*.3gp *.avi *.flv *.mkv *.mov *.mp4 *.m4v'
AUDIO_TYPES = '*.m4a *.aac *.wav *.mp3 *.opus *.oga *.ogg'


# DEFAULT APP TEXT LANGUAGE

LABEL_MESSAGE_BOX = 'Digite a mensagem:'
LABEL_ATTACHMENT_BOX = 'Adicione um anexo:'
BUTTON_OPEN_SHEET = 'Editar arquivo no Excel'

NO_ATTACHMENT = 'SEM ANEXO'
INSERT_IMAGE = 'Imagem'
INSERT_VIDEO = 'Vídeo'
INSERT_AUDIO = 'Áudio'
INSERT_FILE = 'Arquivo'

LABEL_TAB_DROPDOWN = 'Escolha a aba do Excel desejada:'
DEFAULT_TAB_OPTION = 'Selecione uma aba'

LABEL_LINE_ENTRY = 'Digite a linha de início (opcional):'

SEND_CHOOSE_MODE = 'Escolha uma opção de envio:'
SEND_MESSAGE_MODE = 'Apenas Mensagem'
SEND_ATTACHMENT_MODE = 'Apenas Anexo'
SEND_MSG_ATTCH_MODE = 'Mensagem + Anexo'

RESET_BROWSER_TITLE = 'Apagar sessão do WhatsApp'
RESET_BROWSER_TEXT_QUESTION = 'Deseja realmente apagar a sessão salva? Você vai precisar escanear o QR Code de novo na próxima sincronização.'
RESET_BROWSER_TEXT_SUCCESS = 'Sessão apagada com sucesso!'

    # Status
STATUS_DEFAULT = 'Sincronize seu telefone ⇄'

STATUS_SYNCING = 'Sincronizando...'
STATUS_SENDING = 'Enviando...'
STATUS_STOPPING = 'Suspendendo...'

STATUS_SYNCED = 'Sincronizado ⚡︎'
STATUS_DONE = 'Finalizado ⚡︎'
STATUS_STOP = 'Suspenso ⏸'
STATUS_ERROR = 'Interrompido ⚠︎'

STATUS_ESTIMATIVE_CALC = 'Calculando...'
STATUS_ESTIMATIVE_LABEL = 'Estimativa:'

SPEED = 'Tempo de Espera'
    
    # Errors
ERROR_TITLE = 'Ocorreu um erro'

DEFAULT_ERROR = 'Houve um problema no último envio'
FILE_IMAGE_ERROR = 'O arquivo não é uma imagem'
SYNC_ERROR = 'Houve um problema na sincronização'
CONNECTION_ERROR = 'Conexão instável ou inexistente'
SHEET_ERROR = 'Feche a Planilha do Excel antes de prosseguir'
NO_TAB_ERROR = 'Aba inválida. Escolha uma aba existente'

    # Buttons
BUTTON_SYNC = 'Sincronizar'
BUTTON_SEND = 'Iniciar'
BUTTON_STOP = 'Parar'

    #ToolTips

RESET_BROWSER_TOOLTIP = 'Clique aqui se quiser limpar sua sessão do WhatsApp Web. Isso apaga os cookies e o login salvos.\n\n Caso não tenha certeza, evite usá-lo.'
SCALE_TOOLTIP = 'Conexões ou computadores lentos podem ocasionar erros no envio. Aumente o tempo de espera entre as etapas para compensar a lentidão.\n\n Caso não tenha certeza, deixe em: "1.0s".'
N_LIN_TOOLTIP = 'Digite, da aba, o número da linha que deseja iniciar o envio. Quando em branco, a primeira linha é a padrão.\n\n Caso não tenha certeza, deixe em branco.'