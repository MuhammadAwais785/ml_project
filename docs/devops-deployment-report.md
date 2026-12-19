# DevOps Deployment Report: GitHub Actions se Ansible tak

**Project:** Colorectal ML Application  
**Report date:** 19 December 2026  
**Language:** Roman Urdu

## 1. Maqsad aur natija

Is report mein application ka source-code check, browser-based end-to-end (E2E) test, Docker images publish karna, AWS EC2 par chalana, aur WSL se Ansible ke zariye deployment update karna samjhaya gaya hai.

Final deployment mein Angular frontend, PHP REST API, aur Python/scikit-learn model Docker Compose ke zariye EC2 par chal rahe hain. GitHub Actions tested images GHCR par publish karta hai. Ansible EC2 ko WSL se SSH ke zariye configure karta, images pull karta, application start/update karta, aur health checks chalata hai.

**Deployment ka natija:** Ansible recap mein `ok=13`, `changed=3`, `unreachable=0`, `failed=0` tha. Playbook ne backend/model health aur frontend response dono verify kiye. EC2 par API health response mein `status=ok`, `mode=real`, `features=24`, `model_ready=true` report hua.

## 2. System ka naqsha

```text
Developer ka code
       |
       +--> Full-stack CI: PHP API checks + Angular production build
       |
       +--> Integration E2E: Docker Compose + Playwright browser test
                    |
                    +--> E2E pass aur push main par ho:
                           GHCR par backend aur frontend images publish
                    |
                    +--> E2E pass aur main branch ho:
                           GitHub Pages par static Angular frontend deploy

WSL se Ansible command
       |
       +--> SSH connection to EC2
                |
                +--> GHCR se tested images pull
                +--> Docker Compose se live application update
                +--> API/model aur frontend health checks
```

### Is flow ke components

| Component | Kaam |
|---|---|
| Full-stack CI | PHP syntax/API checks aur Angular production build verify karta hai. |
| Integration E2E | Docker mein frontend/API chala kar browser se prediction flow test karta hai. |
| GHCR | Tested backend aur frontend Docker images store karta hai. |
| Docker Compose | EC2 par PHP/model aur Angular/Nginx containers ko ek network mein chalata hai. |
| Ansible | WSL control machine se EC2 configure/deploy karta hai. |
| GitHub Pages | Static Angular frontend publish karta hai; PHP/model backend nahi. |

## 3. GitHub Actions mein kya hota hai

### 3.1 Full-stack CI

Workflow: `.github/workflows/ci.yml`

`main` par push aur `main` ke liye pull request par chalta hai:

- PHP 8.3 environment setup karta hai.
- `php-backend/app.php` aur `php-backend/public/index.php` ka syntax check karta hai.
- PHP API ko start karke `/schema` response verify karta hai.
- Ghalat/khali `/predict` request ke liye expected HTTP 400 aur error response verify karta hai.
- Node.js setup, `npm ci`, aur Angular production build chalata hai.
- Angular build ko downloadable workflow artifact ke taur par upload karta hai.

**Faida:** code merge/publish karne se pehle PHP aur Angular ke bunyadi masail pakar mein aa jate hain.

### 3.2 Integration E2E aur image publishing

Workflow: `.github/workflows/integration-e2e.yml`

- Docker Compose se application images build karke services start karta hai.
- Backend `/health` aur frontend endpoint ready hone ka wait karta hai.
- Playwright/Chromium se browser mein existing prediction flow test karta hai.
- Test fail ho to diagnostics artifact upload karta hai.
- Test ke baad Compose services band karta hai.
- `publish-images` job sirf E2E pass hone ke baad, `main` branch par push event mein chalta hai.
- Backend image `ghcr.io/muhammadawais785/colorectal-ml-backend` aur frontend image `ghcr.io/muhammadawais785/colorectal-ml-frontend` par `latest` aur commit-SHA tags publish hote hain.

GHCR ke dono packages public hain; is deployment mein EC2 ko image pull karne ke liye GHCR token dene ki zaroorat nahi.

**Faida:** EC2 par chhoti machine ke resources use karke Docker images build nahi karni partin. CI ke tested images hi server par pull hote hain.

### 3.3 GitHub Pages

Workflow: `.github/workflows/pages.yml`

Yeh `Integration E2E` workflow complete hone par trigger hota hai, lekin deploy sirf tab karta hai jab E2E successful ho aur branch `main` ho. Pages par **static Angular frontend** deploy hota hai. PHP API aur model GitHub Pages par host nahi hote; live model-backed app EC2 par hai.

**Faida:** static frontend ka public demo link milta hai, jabke backend alag EC2 environment mein rehta hai.

### Code push aur Actions check karne ke aam commands

Code changes commit/push karne se pehle status check karein aur sirf intended files stage karein:

```bash
git status
git add <intended-files>
git commit -m "Describe the change"
git push origin main
```

Phir GitHub repository ke **Actions** tab mein `Full-stack CI` aur `Integration E2E` run check karein. Main branch par E2E successful hone par `publish-images` bhi successful hona chahiye. Pages deployment us successful main-branch E2E ke baad check karein.

> Pull request par CI/E2E checks chal sakte hain, magar image publishing job sirf `main` par push ke liye configured hai.

## 4. Docker Compose aur network ports

Configuration: `compose.yaml`

- `php-backend` container PHP API ke saath Python inference environment/model chalata hai.
- `frontend` container Angular production build ko Nginx se serve karta hai.
- Nginx `/api` requests Docker network par PHP service ko forward karta hai.
- EC2 production `.env` mein `FRONTEND_PORT=80` aur `BACKEND_PORT=8000` set hote hain.
- Backend host port `127.0.0.1:8000` par bind hota hai, is liye woh public internet par expose nahi hota.
- Frontend public HTTP port 80 par available hota hai.

Local E2E workflow ke ports production se mukhtalif ho sakte hain: wahan backend port 8000 aur frontend port 8080 use hote hain.

**Faida:** users frontend se API use karte hain, lekin backend port ko AWS security group mein public karne ki zaroorat nahi.

## 5. EC2 ki pehli/manual tayyari

EC2 Ubuntu instance ke liye:

- SSH user `ubuntu` hai.
- Security group mein SSH port 22 sirf trusted/current client IP ke liye allow karein.
- HTTP port 80 website users ke liye allow karein.
- Backend port 8000 ko public na karein.
- AWS billing/free-tier eligibility account aur region par depend karti hai; AWS Billing console mein verify karein.

Pehle manual deployment ke dauran public repository EC2 par `/home/ubuntu/ml_project` mein clone hui aur Compose stack wahan chala. Isi maujooda directory ko Ansible baad mein update karta hai, taa-ke alag Compose stack bana kar port collision na ho.

## 6. WSL par Ansible control machine tayyar karna

Ansible EC2 par nahi, **WSL Ubuntu control machine** par install/run hota hai. WSL SSH se EC2 tak commands chalata hai.

### 6.1 Ansible install

WSL terminal mein:

```bash
sudo apt update
sudo apt install -y ansible
```

Is setup par `apt install` ne 25.1 MB download kiya aur 262 MB additional disk space dikhayi. Ansible ka kaam EC2 se connect hona hai; EC2 par Ansible install karna zaroori nahi.

### 6.2 Private SSH key ko WSL mein copy karna

Windows drive `D:` WSL mein `/mnt/d/` ke neeche nazar aati hai. Directory name mein spaces hon to path quotes mein rakhein:

```bash
mkdir -p ~/.ssh
cp "/mnt/d/SOFTWARE ENGINEERING/DEVOPS/ml-key-pair-aws.pem" ~/.ssh/colorectal-ec2.pem
chmod 400 ~/.ssh/colorectal-ec2.pem
```

`chmod 400` key ko owner-only readable banata hai; SSH is restricted permission ko require kar sakta hai. `.pem` key ko GitHub, repository, chat, ya kisi aur ke saath share/commit na karein.

### 6.3 Inventory banana

Project root se:

```bash
cd /mnt/d/colorectal_ml_app
cp ansible/inventory.ini.example ansible/inventory.ini
nano ansible/inventory.ini
```

Inventory mein host group aur **poori host line** honi chahiye. `EC2_PUBLIC_IP` ko EC2 console ke current Public IPv4 se replace karein. `http://`, trailing slash, ya sirf standalone IP na likhein:

```ini
[ec2]
colorectal-ec2 ansible_host=EC2_PUBLIC_IP ansible_user=ubuntu ansible_ssh_private_key_file=/home/awais/.ssh/colorectal-ec2.pem
```

`inventory.ini` local machine ki deployment details rakhti hai aur Git-ignore mein hai. Public IP badal jaye to inventory update karein.

### 6.4 SSH host ko pehli dafa trust karna

Apni EC2 IP use karke WSL se SSH karein:

```bash
ssh -i ~/.ssh/colorectal-ec2.pem ubuntu@EC2_PUBLIC_IP
```

Agar SSH pehli connection par host authenticity pooche, IP ko AWS EC2 instance ke IP se match karke hi `yes` likhein. EC2 shell mein pohanchne ke baad `exit` se WSL par laut aayein.

**Faida:** host key local `known_hosts` mein save hoti hai; Ansible ko interactive fingerprint prompt ka intezar nahi karna parta. Host-key checking disable na karein.

## 7. Ansible commands: check se deployment tak

Repo `D:` drive (`/mnt/d`) par hai, jise WSL world-writable report kar sakta hai. Is wajah se Ansible `ansible.cfg` ignore karne ki warning de sakta hai. Inventory ko command line par `-i` se explicitly dena is setup mein zaroori hai.

### 7.1 Playbook syntax check

```bash
ansible-playbook -i ansible/inventory.ini --syntax-check ansible/deploy.yml
```

**Maqsad:** YAML/playbook structure parse hota hai ya nahi verify karta hai. Yeh EC2 par deployment nahi karta. Natija `playbook: ansible/deploy.yml` tha.

### 7.2 SSH/Ansible connectivity test

```bash
ansible -i ansible/inventory.ini ec2 -m ping
```

**Maqsad:** inventory ke `ec2` group se SSH connection aur Ansible module execution verify karna. Sahi connection par `pong` aata hai.

### 7.3 EC2 par deploy/update

```bash
ansible-playbook -i ansible/inventory.ini ansible/deploy.yml
```

**Playbook kya karta hai:**

1. EC2 facts collect karta hai.
2. Docker repository ke prerequisites install/ensure karta hai.
3. Docker signing key aur Ubuntu APT source configure karta hai.
4. Docker Engine/Compose packages installed aur Docker service enabled ensure karta hai.
5. Public repository ko `/home/ubuntu/ml_project` mein checkout/update karta hai.
6. `.env` mein `IMAGE_TAG=latest`, `FRONTEND_PORT=80`, `BACKEND_PORT=8000` set karta hai.
7. GHCR se images pull karta hai.
8. `docker compose up -d --no-build` se current stack update karta hai—EC2 par image build nahi karta.
9. API health response mein `status=ok` aur `model_ready=true` ka wait/check karta hai.
10. Frontend par HTTP 200 response check karta hai.

Pichle successful run ka recap `ok=13`, `changed=3`, `unreachable=0`, `failed=0` tha.

### 7.4 Deployment ke baad verify karna

Browser mein:

```text
http://EC2_PUBLIC_IP
```

API ko EC2 SSH session ke andar check karne ke liye:

```bash
curl http://127.0.0.1:8000/health
sudo docker ps
sudo docker compose ls
```

`/health` ka successful response `status: ok` aur `model_ready: true` dikhata hai. `docker ps` running containers aur mapped ports dikhata hai.

## 8. Is process ke dauran aaye errors aur unka hal

| Error/observation | Wajah | Hal |
|---|---|---|
| `ansible.cfg` ignored / no inventory parsed | WSL ka `/mnt/d` world-writable report hua, is liye Ansible config source ignore hua. | Commands mein `-i ansible/inventory.ini` explicitly use kiya. |
| `Host key verification failed` aur `ssh_askpass` error | Ansible se pehle WSL SSH host key trust nahi hui thi; Ansible khud interactive prompt ka jawab nahi de sakta. | WSL se manual `ssh -i ... ubuntu@IP` karke IP verify ki, prompt par `yes` diya, phir Ansible ping chalaya. |
| EC2 ke andar `ansible: command not found` | Ansible WSL control node par install hai, EC2 par nahi. | `exit` karke WSL prompt par wapas aaye aur Ansible commands WSL se chalaye. |
| `127.0.0.1:8000 failed: port is already allocated` | Purana live Compose stack `/home/ubuntu/ml_project` mein pehle se port 8000 aur port 80 use kar raha tha. | Playbook ko usi existing directory par point kiya, taa-ke naya duplicate stack banane ke bajaye existing project update ho. |
| Python interpreter discovery warning | Ansible managed Ubuntu par Python interpreter auto-detect karta hai; future interpreter install se discovered path badal sakta hai. | Yeh warning deployment ko fail nahi karti. Run successful raha; future mein zaroorat par inventory/playbook mein explicit interpreter set kiya ja sakta hai. |

## 9. GitHub Actions aur Ansible ka rishta

GitHub Actions code check, E2E test, aur successful `main` run par Docker images publish karta hai. Ansible **automatic GitHub Actions deployment nahi** hai: abhi operator WSL terminal se Ansible playbook chalata hai.

Agli application release ke aam steps:

1. Code change commit/push karein.
2. GitHub Actions mein `Full-stack CI` aur `Integration E2E` statuses verify karein.
3. `main` push ke baad `publish-images` successful aur GHCR images updated verify karein.
4. WSL project folder se Ansible deploy command chalayein:

   ```bash
   cd /mnt/d/colorectal_ml_app
   ansible-playbook -i ansible/inventory.ini ansible/deploy.yml
   ```

5. Deployment recap aur health checks pass hone ke baad `http://EC2_PUBLIC_IP` verify karein.

## 10. Security aur limitations

- Current EC2 web access **HTTP** par hai; HTTPS/domain abhi configure nahi.
- Sensitive ya patient data HTTP par submit na karein. Project clinical tool nahi hai.
- AWS security group mein backend port 8000 public na karein; Compose use localhost par bind karta hai.
- `.pem`, `.env`, aur real `ansible/inventory.ini` GitHub par commit na karein.
- GitHub Pages static Angular frontend hai; PHP API/model EC2 par chalte hain.
- AWS Free Tier/billing account-specific hai; AWS Billing mein charges verify karte rahen.

## 11. Glossary

- **CI (Continuous Integration):** har relevant code change par automated checks/build.
- **E2E (End-to-End):** browser se user workflow ko frontend, API, aur model tak test karna.
- **GHCR:** GitHub Container Registry; Docker images ka storage.
- **Docker image:** application aur runtime/dependencies ka packaged template.
- **Container:** chalti hui Docker image instance.
- **Ansible control node:** yahan WSL machine; yahin se playbook chalti hai.
- **Inventory:** Ansible ko batati hai ke kaunse hosts par connect karna hai.
- **Playbook:** YAML instructions jo server setup/deployment automate karti hain.
- **Idempotency:** playbook dobara chalane par pehle se sahi configuration ko unnecessarily duplicate na karna.
