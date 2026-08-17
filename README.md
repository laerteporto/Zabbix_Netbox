### Projeto com integração entre zabbix e netbox através do script em json para atualização do inventário com atualização via cron. 


<img width="900" height="400" alt="Zabbix_netbox drawio" src="https://github.com/user-attachments/assets/01280cb3-622f-433f-88d7-01106351adc5" />

## Integração Automatizada entre Zabbix e NetBox

Este projeto tem como objetivo manter a sincronização automática entre os ambientes de monitoramento e inventário de infraestrutura, utilizando o Zabbix como fonte de dados operacional e o NetBox como plataforma de documentação e gestão de ativos.

A integração é realizada por meio de um script Python (`sync_zanet.py`), responsável por consultar dispositivos cadastrados no Zabbix através de autenticação baseada em API Token. As informações coletadas são processadas e convertidas para um formato JSON padronizado, permitindo a comunicação eficiente entre as duas plataformas.

O fluxo de funcionamento consiste em:

1. O Zabbix armazena e monitora os dispositivos da infraestrutura.
2. O script `sync_zanet.py` consulta periodicamente os dados utilizando a API do Zabbix.
3. As informações são tratadas e convertidas para JSON.
4. O NetBox recebe os dados e executa a criação ou atualização dos ativos existentes.
5. Qualquer alteração realizada no Zabbix, como inclusão de novos dispositivos, alteração de hostname, endereço IP, interfaces ou demais atributos monitorados, é automaticamente refletida no NetBox.

Para garantir a consistência das informações entre as plataformas, a execução do processo é automatizada através do Cron Linux, que agenda a sincronização em intervalos definidos. Dessa forma, tanto o ambiente de monitoramento quanto a documentação da infraestrutura permanecem constantemente atualizados, reduzindo atividades manuais, eliminando inconsistências de inventário e aumentando a confiabilidade das informações operacionais.

### Principais Benefícios

* Sincronização automática entre Zabbix e NetBox.
* Redução de atividades manuais de cadastro e atualização.
* Atualização contínua do inventário de ativos.
* Padronização das informações da infraestrutura.
* Melhoria na governança e rastreabilidade dos ativos.
* Ambiente totalmente baseado em Docker Compose.
* Integração segura utilizando autenticação por API Token.

### Arquitetura da Solução

**Cron Linux** → Executa periodicamente o processo de sincronização.

**Zabbix** → Fonte de monitoramento e inventário operacional.

**sync_zanet.py (JSON/API)** → Responsável pela coleta, tratamento e envio dos dados.

## Atualização do zabbix com netbox ##

*/5 * * * * cd /home/laerte/zabbix && /usr/bin/python3 sync_zanet.py >> sync_cron.log 2>&1

**NetBox** → Plataforma de documentação, inventário e gestão da infraestrutura.

A arquitetura foi projetada para ser simples, escalável e de fácil manutenção, permitindo que ambientes de diferentes portes mantenham seus inventários sempre sincronizados com os dados reais de monitoramento.
