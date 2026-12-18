<#
.SYNOPSIS
    Provisions the three VirtualBox VMs for the ICS Simulation & Cybersecurity Project:
      - VM1: ics-scada-vm (Ubuntu 24.04 LTS)  - OT IP 10.10.50.10/24 | SSH 127.0.0.1:2211 | SCADA 1880/8443
      - VM2: ics-plc-vm   (Ubuntu 24.04 LTS)  - OT IP 10.10.50.20/24 | SSH 127.0.0.1:2212 | OpenPLC 8080
      - VM3: ics-kali-vm  (Kali Linux 2026.3) - OT IP 10.10.50.30/24 | SSH 127.0.0.1:2213 | Promiscuous OT NIC
.NOTES
    All 3 VMs share an isolated VirtualBox Internal Network named 'ics-ot-net' (10.10.50.0/24).
    Adapter 1 (NAT) provides management SSH port-forwarding from localhost and initial package access.
#>

$ErrorActionPreference = "Stop"

$VBox        = "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
$UbuntuOva   = "$env:USERPROFILE\.cloud_task_manager_cache\noble-server-cloudimg-amd64.ova"
$CacheDir    = "$env:USERPROFILE\.ics_lab_cache"
$KaliArchive = Join-Path $CacheDir "kali-linux-2026.3-cloud-genericcloud-amd64.tar.xz"
$CredFile    = Join-Path $CacheDir "ics_credentials.json"
$PubKeyPath  = "$env:USERPROFILE\.ssh\ics_lab_ed25519.pub"
$SeedScript  = Join-Path $PSScriptRoot "make_seed_iso.py"
$VBoxVmRoot  = "$env:USERPROFILE\VirtualBox VMs"
$IntNetName  = "ics-ot-net"

foreach ($p in @($VBox, $UbuntuOva, $KaliArchive, $CredFile, $PubKeyPath, $SeedScript)) {
    if (-not (Test-Path $p)) { throw "Required file not found: $p" }
}

$Creds  = Get-Content $CredFile -Raw | ConvertFrom-Json
$PubKey = (Get-Content $PubKeyPath -Raw).Trim()

$existingVms = & $VBox list vms

# =====================================================================
# PART 1: Provision VM1 (ics-scada-vm) and VM2 (ics-plc-vm) from Ubuntu OVA
# =====================================================================
$UbuntuVMs = @(
    @{
        Name    = "ics-scada-vm"
        CPUs    = 1
        MemMB   = 2048
        IP      = "10.10.50.10"
        Mac1    = "080027AA1001"
        Mac1Col = "08:00:27:aa:10:01"
        Mac2    = "080027AA1002"
        Mac2Col = "08:00:27:aa:10:02"
        SshPort = 2211
        ExtraPF = @(
            "nodered,tcp,127.0.0.1,1880,,1880",
            "scada_https,tcp,127.0.0.1,8443,,443"
        )
    },
    @{
        Name    = "ics-plc-vm"
        CPUs    = 1
        MemMB   = 2048
        IP      = "10.10.50.20"
        Mac1    = "080027BB2001"
        Mac1Col = "08:00:27:bb:20:01"
        Mac2    = "080027BB2002"
        Mac2Col = "08:00:27:bb:20:02"
        SshPort = 2212
        ExtraPF = @(
            "openplc_ui,tcp,127.0.0.1,8080,,8080"
        )
    }
)

foreach ($vm in $UbuntuVMs) {
    $name = $vm.Name
    Write-Host "`n=============================================" -ForegroundColor Cyan
    Write-Host "Provisioning Ubuntu VM: $name ($($vm.IP))" -ForegroundColor Cyan
    Write-Host "=============================================" -ForegroundColor Cyan

    if ($existingVms -match "`"$name`"") {
        Write-Host "VM '$name' already exists. Skipping." -ForegroundColor Yellow
        continue
    }

    Write-Host "[1/5] Importing Ubuntu 24.04 Cloud OVA..."
    & $VBox import $UbuntuOva --vsys 0 --vmname $name --cpus $vm.CPUs --memory $vm.MemMB --unit 9 --ignore

    Write-Host "[2/5] Configuring hardware, NAT + Isolated Internal Network ($IntNetName)..."
    & $VBox modifyvm $name `
        --cpus $vm.CPUs `
        --memory $vm.MemMB `
        --vram 16 `
        --graphicscontroller vmsvga `
        --audio-enabled off `
        --uart1 off `
        --nic1 nat `
        --nictype1 82540EM `
        --macaddress1 $vm.Mac1 `
        --natpf1 "ssh,tcp,127.0.0.1,$($vm.SshPort),,22" `
        --nic2 intnet `
        --intnet2 $IntNetName `
        --nictype2 82540EM `
        --macaddress2 $vm.Mac2 `
        --boot1 disk `
        --boot2 none `
        --boot3 none `
        --boot4 none

    foreach ($pf in $vm.ExtraPF) {
        & $VBox modifyvm $name --natpf1 $pf
    }

    Write-Host "[3/5] Generating cloud-init NoCloud seed ISO..."
    $seedDir = Join-Path $CacheDir "seed_$name"
    New-Item -ItemType Directory -Force -Path $seedDir | Out-Null

    $userData = @"
#cloud-config
hostname: $name
fqdn: $name.ics.local
manage_etc_hosts: true
users:
  - name: $($Creds.vm_user)
    sudo: ALL=(ALL) NOPASSWD:ALL
    groups: [sudo]
    shell: /bin/bash
    lock_passwd: false
    ssh_authorized_keys:
      - $PubKey
chpasswd:
  expire: false
  list:
    - $($Creds.vm_user):$($Creds.vm_password)
ssh_pwauth: false
package_update: false
runcmd:
  - echo "10.10.50.10 ics-scada-vm" >> /etc/hosts
  - echo "10.10.50.20 ics-plc-vm" >> /etc/hosts
  - echo "10.10.50.30 ics-kali-vm" >> /etc/hosts
"@

    $metaData = @"
instance-id: $name-001
local-hostname: $name
"@

    $netConfig = @"
version: 2
ethernets:
  mgmt-nic:
    match:
      macaddress: "$($vm.Mac1Col)"
    dhcp4: true
    dhcp4-overrides:
      route-metric: 100
  ot-nic:
    match:
      macaddress: "$($vm.Mac2Col)"
    dhcp4: false
    addresses:
      - $($vm.IP)/24
"@

    $udPath  = Join-Path $seedDir "user-data"
    $mdPath  = Join-Path $seedDir "meta-data"
    $ncPath  = Join-Path $seedDir "network-config"
    $isoPath = Join-Path $CacheDir "seed-$name.iso"

    [System.IO.File]::WriteAllText($udPath, ($userData -replace "`r`n", "`n"), (New-Object System.Text.UTF8Encoding($false)))
    [System.IO.File]::WriteAllText($mdPath, ($metaData -replace "`r`n", "`n"), (New-Object System.Text.UTF8Encoding($false)))
    [System.IO.File]::WriteAllText($ncPath, ($netConfig -replace "`r`n", "`n"), (New-Object System.Text.UTF8Encoding($false)))

    & python $SeedScript --output $isoPath --user-data $udPath --meta-data $mdPath --network-config $ncPath

    Write-Host "[4/5] Attaching cloud-init seed ISO..."
    $vmInfo = & $VBox showvminfo $name --machinereadable
    $ideCtrl = "IDE"
    foreach ($line in $vmInfo) {
        if ($line -match '^storagecontrollername\d+="([^"]*IDE[^"]*)"') {
            $ideCtrl = $Matches[1]
            break
        }
    }
    & $VBox storageattach $name --storagectl $ideCtrl --port 0 --device 0 --type dvddrive --medium $isoPath

    Write-Host "[5/5] Starting $name (headless)..."
    & $VBox startvm $name --type headless
}

# =====================================================================
# PART 2: Provision VM3 (ics-kali-vm) from Official Kali 2026.3 Cloud Image
# =====================================================================
$kaliName = "ics-kali-vm"
Write-Host "`n=============================================" -ForegroundColor Magenta
Write-Host "Provisioning Kali Linux VM: $kaliName (10.10.50.30)" -ForegroundColor Magenta
Write-Host "=============================================" -ForegroundColor Magenta

if ($existingVms -match "`"$kaliName`"") {
    Write-Host "VM '$kaliName' already exists. Skipping." -ForegroundColor Yellow
} else {
    $kaliVmDir = Join-Path $VBoxVmRoot $kaliName
    New-Item -ItemType Directory -Force -Path $kaliVmDir | Out-Null
    $kaliVdi = Join-Path $kaliVmDir "$kaliName.vdi"

    if (-not (Test-Path $kaliVdi)) {
        Write-Host "[1/6] Extracting Kali 2026.3 genericcloud raw disk..."
        $tmpExtract = Join-Path $CacheDir "kali_extract"
        if (Test-Path $tmpExtract) { Remove-Item -Recurse -Force $tmpExtract }
        New-Item -ItemType Directory -Force -Path $tmpExtract | Out-Null
        & tar -xf $KaliArchive -C $tmpExtract
        $rawDisk = Join-Path $tmpExtract "disk.raw"
        if (-not (Test-Path $rawDisk)) { throw "disk.raw not found after extracting $KaliArchive" }

        Write-Host "[2/6] Converting disk.raw to dynamic VDI (15 GB max)..."
        & $VBox convertfromraw $rawDisk $kaliVdi --format VDI
        & $VBox modifymedium disk $kaliVdi --resize 15360

        Write-Host "Cleaning up temporary disk.raw..."
        Remove-Item -Recurse -Force $tmpExtract
    }

    Write-Host "[3/6] Creating VirtualBox VM '$kaliName' (Debian_64 / UEFI / VirtIO NICs)..."
    & $VBox createvm --name $kaliName --ostype "Debian_64" --register --basefolder $VBoxVmRoot

    & $VBox modifyvm $kaliName `
        --cpus 2 `
        --memory 2048 `
        --vram 16 `
        --firmware efi `
        --chipset ich9 `
        --graphicscontroller vmsvga `
        --audio-enabled off `
        --rtcuseutc on `
        --nic1 nat `
        --nictype1 virtio `
        --macaddress1 "080027CC3001" `
        --natpf1 "ssh,tcp,127.0.0.1,2213,,22" `
        --nic2 intnet `
        --intnet2 $IntNetName `
        --nictype2 virtio `
        --macaddress2 "080027CC3002" `
        --nicpromisc2 allow-all `
        --boot1 disk `
        --boot2 none `
        --boot3 none `
        --boot4 none

    Write-Host "[4/6] Generating Kali cloud-init NoCloud seed ISO..."
    $seedDir = Join-Path $CacheDir "seed_$kaliName"
    New-Item -ItemType Directory -Force -Path $seedDir | Out-Null

    $kaliUserData = @"
#cloud-config
hostname: $kaliName
fqdn: $kaliName.ics.local
manage_etc_hosts: true
growpart:
  mode: auto
  devices: ['/']
resize_rootfs: true
users:
  - name: $($Creds.vm_user)
    sudo: ALL=(ALL) NOPASSWD:ALL
    groups: [sudo]
    shell: /bin/bash
    lock_passwd: false
    ssh_authorized_keys:
      - $PubKey
chpasswd:
  expire: false
  list:
    - $($Creds.vm_user):$($Creds.vm_password)
ssh_pwauth: false
write_files:
  - path: /etc/systemd/network/10-mgmt-nic.network
    content: |
      [Match]
      MACAddress=08:00:27:cc:30:01
      [Network]
      DHCP=ipv4
      [DHCPv4]
      RouteMetric=100
  - path: /etc/systemd/network/20-ot-nic.network
    content: |
      [Match]
      MACAddress=08:00:27:cc:30:02
      [Network]
      Address=10.10.50.30/24
runcmd:
  - echo "10.10.50.10 ics-scada-vm" >> /etc/hosts
  - echo "10.10.50.20 ics-plc-vm" >> /etc/hosts
  - echo "10.10.50.30 ics-kali-vm" >> /etc/hosts
  - systemctl enable systemd-networkd || true
  - systemctl restart systemd-networkd || true
  - systemctl enable ssh || true
  - systemctl restart ssh || true
"@

    $kaliMetaData = @"
instance-id: $kaliName-001
local-hostname: $kaliName
"@

    $kaliNetConfig = @"
version: 2
ethernets:
  mgmt-nic:
    match:
      macaddress: "08:00:27:cc:30:01"
    dhcp4: true
  ot-nic:
    match:
      macaddress: "08:00:27:cc:30:02"
    dhcp4: false
    addresses:
      - 10.10.50.30/24
"@

    $udPath  = Join-Path $seedDir "user-data"
    $mdPath  = Join-Path $seedDir "meta-data"
    $ncPath  = Join-Path $seedDir "network-config"
    $isoPath = Join-Path $CacheDir "seed-$kaliName.iso"

    [System.IO.File]::WriteAllText($udPath, ($kaliUserData -replace "`r`n", "`n"), (New-Object System.Text.UTF8Encoding($false)))
    [System.IO.File]::WriteAllText($mdPath, ($kaliMetaData -replace "`r`n", "`n"), (New-Object System.Text.UTF8Encoding($false)))
    [System.IO.File]::WriteAllText($ncPath, ($kaliNetConfig -replace "`r`n", "`n"), (New-Object System.Text.UTF8Encoding($false)))

    & python $SeedScript --output $isoPath --user-data $udPath --meta-data $mdPath --network-config $ncPath

    Write-Host "[5/6] Attaching SATA controller (VDI + cloud-init seed ISO)..."
    & $VBox storagectl $kaliName --name "SATA" --add sata --controller IntelAhci --portcount 2
    & $VBox storageattach $kaliName --storagectl "SATA" --port 0 --device 0 --type hdd --medium $kaliVdi
    & $VBox storageattach $kaliName --storagectl "SATA" --port 1 --device 0 --type dvddrive --medium $isoPath

    Write-Host "[6/6] Starting $kaliName (headless)..."
    & $VBox startvm $kaliName --type headless
}

Write-Host "`nAll 3 ICS VMs provisioned and starting!" -ForegroundColor Green
& $VBox list runningvms
