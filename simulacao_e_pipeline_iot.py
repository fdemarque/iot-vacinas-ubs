import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def gerar_dados_brutos():
    """Gera o dataset de temperatura com anomalias intencionais."""
    # Parâmetros
    dias = 7
    frequencia = '5min'
    data_inicio = pd.Timestamp('2023-10-01 00:00:00')
    datas = pd.date_range(start=data_inicio, periods=(dias * 24 * 60) // 5, freq=frequencia)
    n_amostras = len(datas)
    
    # Base: ruído gaussiano mantendo a maioria entre 2 e 8 (média 5, desvio 1)
    np.random.seed(42)
    temperatura = np.random.normal(loc=5.0, scale=0.8, size=n_amostras)
    temperatura = np.clip(temperatura, 2.0, 8.0)
    
    # Adicionar ruído contínuo do sensor
    ruido_sensor = np.random.normal(loc=0.0, scale=0.5, size=n_amostras)
    temperatura += ruido_sensor
    
    # Inserir lacunas (NaN) simulando queda de rede (aprox 5% dos dados)
    indices_nan = np.random.choice(n_amostras, size=int(n_amostras * 0.05), replace=False)
    temperatura[indices_nan] = np.nan
    
    # Inserir outliers (picos simulando porta aberta)
    num_outliers = 15
    indices_outliers = np.random.choice(n_amostras, size=num_outliers, replace=False)
    temperatura[indices_outliers] = np.random.uniform(14.0, 16.0, size=num_outliers)
    
    df = pd.DataFrame({'timestamp': datas, 'temperatura_bruta': temperatura})
    return df

def preprocessar_dados(df):
    """Aplica o pipeline de limpeza e suavização nos dados brutos."""
    df_proc = df.copy()
    
    # 1. Tratamento de Lacunas (Interpolação Linear)
    # Interpolação linear para preencher os valores NaN baseados nos pontos vizinhos
    df_proc['temperatura_proc'] = df_proc['temperatura_bruta'].interpolate(method='linear')
    
    # Se houver NaN nas bordas (início/fim), preencher com bfill/ffill
    df_proc['temperatura_proc'] = df_proc['temperatura_proc'].bfill().ffill()
    
    # 2. Remoção de Outliers (Z-Score simplificado ou limite de Desvio Padrão)
    # Valores de temperatura acima de um limite irrealista gerados por erro de leitura rápido
    # Calculando a média e desvio padrão para substituir picos absurdos
    media = df_proc['temperatura_proc'].mean()
    desvio = df_proc['temperatura_proc'].std()
    limite_superior = media + (3 * desvio)
    
    # Substituindo outliers por NaN e re-interpolando para remover picos instantâneos
    outliers_mask = df_proc['temperatura_proc'] > limite_superior
    df_proc.loc[outliers_mask, 'temperatura_proc'] = np.nan
    df_proc['temperatura_proc'] = df_proc['temperatura_proc'].interpolate(method='linear')
    
    # 3. Filtro de Média Móvel (Suavização / Moving Average)
    # Aplicando janela de 3 períodos (15 minutos) para suavizar o ruído do sensor
    df_proc['temperatura_proc'] = df_proc['temperatura_proc'].rolling(window=3, center=True).mean()
    
    # Preencher NaN gerados pelo rolling (nas pontas)
    df_proc['temperatura_proc'] = df_proc['temperatura_proc'].bfill().ffill()
    
    return df_proc

def exportar_e_visualizar(df):
    """Salva os arquivos CSV e gera o plot comparativo em subplots."""
    # Exportação
    df_bruto = df[['timestamp', 'temperatura_bruta']]
    df_processado = df[['timestamp', 'temperatura_proc']]
    
    df_bruto.to_csv('dados_sensor_brutos.csv', index=False)
    df_processado.to_csv('dados_sensor_processados.csv', index=False)
    print("Arquivos CSV exportados com sucesso.")
    
    # Visualização
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 10), sharex=True)
    
    # Plot 1: Dados Brutos
    ax1.plot(df['timestamp'], df['temperatura_bruta'], color='salmon', alpha=0.9, label='Dados Brutos (Ruídos, Lacunas e Outliers)')
    ax1.axhline(y=8, color='red', linestyle='--', alpha=0.7, label='Limite Máximo Crítico (8°C)')
    ax1.axhline(y=2, color='orange', linestyle='--', alpha=0.7, label='Limite Mínimo (2°C)')
    ax1.set_title('Pipeline IoT (Antes): Dados Brutos do Sensor', fontsize=14, fontweight='bold')
    ax1.set_ylabel('Temperatura (°C)')
    ax1.legend(loc='upper right')
    ax1.grid(True, linestyle=':', alpha=0.7)
    
    # Plot 2: Dados Processados
    ax2.plot(df['timestamp'], df['temperatura_proc'], color='steelblue', linewidth=1.5, label='Dados Processados (Tratados e Suavizados)')
    ax2.axhline(y=8, color='red', linestyle='--', alpha=0.7, label='Limite Máximo Crítico (8°C)')
    ax2.axhline(y=2, color='orange', linestyle='--', alpha=0.7, label='Limite Mínimo (2°C)')
    ax2.set_title('Pipeline IoT (Depois): Dados Pré-processados', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Tempo', fontsize=12)
    ax2.set_ylabel('Temperatura (°C)')
    ax2.legend(loc='upper right')
    ax2.grid(True, linestyle=':', alpha=0.7)
    
    plt.tight_layout()
    plt.savefig('comparativo_pipeline.png', dpi=300, bbox_inches='tight')
    print("Gráfico 'comparativo_pipeline.png' gerado com sucesso.")

if __name__ == '__main__':
    # 1. Gerar Dados Sintéticos (Item 4.2)
    df_dados = gerar_dados_brutos()
    
    # 2. Pré-processamento e Limpeza (Item 4.4)
    df_dados = preprocessar_dados(df_dados)
    
    # 3. Exportação e Visualização Comparativa (Item 4.7 e 4.4)
    exportar_e_visualizar(df_dados)
