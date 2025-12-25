### About the Project
Universal Telegram bot with an easy transition configuration mechanism.

> About once a year people come to me asking for a Telegram bot. Like, give us this kind of questionnaire.
> Or just provide some information. Or something else.
> I got tired of building a bot each time for every such project.

The project aims to relieve the headache of building a Telegram bot when you just need to create a couple of transitions and check in the database what the user requested.
I sincerely hope that over time the functionality will become wider.

Currently, the project consists of three applications:
1. Bot. Reads graph.yaml and forms a transition map based on it
2. Backend. Simply connects to the database and exposes it to the web.
3. Web. Simple access to information from the database.

> 🚨⚠️📢 Don't keep this bot on a VDS without any protection mechanisms
> While the bot itself might be fine, there are questions about the security of the backend and frontend
> It's better to keep this thing somewhere in your local network. And if you want it on a VDS, think about
> the security of your users' data

### About the Bot

Its main advantage is flexibility and dynamics. At startup, it reads the graph from a file and builds its logic based on it.
Graph structure:
  1. Nodes:
    1) Buttons. Here we set the text and several buttons
    2) Questionnaire. Here we set a question and wait for a response from the user
  2. Edges. Also known as connections, transitions between graph nodes. In practice, they are represented as buttons

There are two anchors in the configuration:
1. You need to specify separately where the bot should start from.
2. The `end_conversation` node is optional. It terminates the bot's work with the user in the current session.

I would recommend starting with pen and paper rather than studying how to launch this thing.
Perhaps someday a constructor will appear, but that's only ahead.
![graph](cache/graph.png)
And at the point when you have everything drawn and you know what to call each element, you can go to the settings


### About the Backend

I have nothing much to say here, as this manual is more intended for the average user.


### About the Frontend

Just a small web interface that allows you to easily view records in the database.
Records are displayed according to the rule: user -> session -> chat.
![](cache/front.png)
 

### System Setup

> Actions are designed for ubuntu ^24.04

Connect Docker repository:
```bash
# Add Docker's official GPG key:
sudo apt update
sudo apt install ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

# Add the repository to Apt sources:
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Signed-By: /etc/apt/keyrings/docker.asc
EOF

sudo apt update
```

Install Docker: 
```bash
sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

Configure user and reboot:
```bash
sudo usermod -a -G docker $USER
sudo reboot
```


### Configuring the Project

> Perform the actions below only once

Copy the sample secrets and edit it:
```bash
cp .env.example .env
```

Inside the secret, token generation is required. You can do it like this:
```bash
openssl rand -hex 32
```

This is how we start the bot:
```bash
docker compose up -d
```

And this is how we check that everything is working:
```bash
docker ps
```
> There should be no restarts in the output

If there are problems - read the logs, fix them:
```bash
docker compose logs -f
```

Create a user for access to the admin panel:
```bash
curl -X POST http://localhost:5000/api/create-admin \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "your_secure_password",
    "secret_key": "your_admin_creation_key"
  }'

```

When all stages have been completed successfully, go edit `graph.yaml`. A sample with full functionality can be found in `graph.orig.yaml`.