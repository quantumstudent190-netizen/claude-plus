-- ChunkLOD (LocalScript, StarterPlayerScripts): draw only what the camera can see, and lighter copies far away.
-- Setup: the world is MeshParts in chunks (one mesh per chunk+material, e.g. 240 studs). Far copies live in
-- ReplicatedStorage.WorldLOD.L1/L2/L3 named <piece>_L1.. (from lod.py: each level drops islands/faces under 1/2/4 studs).
-- Rules learned: check every piece every frame (a few hundred is cheap) so a fast camera turn never shows a gap;
-- keep anything within KEEP_NEAR; 0.35 s grace before hiding; 8% hysteresis on distance bands; never touch the
-- server's copy (all Parent changes are local). Test with TestEye/TestLook attributes (the game camera overrides a
-- Scriptable camera in play tests) and the ChunkCount BindableFunction.
local plr=game:GetService("Players").LocalPlayer local RS=game:GetService("RunService") local RepS=game:GetService("ReplicatedStorage")
local ROOT=workspace:WaitForChild("World") local LODS=RepS:WaitForChild("WorldLOD",30)
local holder=Instance.new("Folder") holder.Name="WorldLOD" holder.Parent=workspace
local BAND={250,500,1000} -- each time the distance doubles, the smallest piece kept doubles
local MARGIN=math.rad(18) local KEEP_NEAR=90 local HIDE_AFTER=0.35
local pieces={}
for _,p in ROOT:GetDescendants() do if p:IsA("MeshPart") then
	local rec={full=p,home=p.Parent,pos=p.Position,r=p.Size.Magnitude/2,lv=0,shown=true,lastSeen=os.clock(),interior=p.Name:find("i__")~=nil,lod={}}
	if LODS then for k=1,3 do local f=LODS:FindFirstChild("L"..k) local q=f and f:FindFirstChild(p.Name.."_L"..k) if q then rec.lod[k]=q q.Parent=nil end end end
	pieces[#pieces+1]=rec end end
local function current(rec) if rec.lv==0 then return rec.full end return rec.lod[rec.lv] end
local function put(rec,lv,show)
	if lv==rec.lv and show==rec.shown then return end
	local old=current(rec) local new=(lv==0) and rec.full or rec.lod[lv]
	if old and old~=new then old.Parent=nil end
	if new then new.Parent=show and ((lv==0) and rec.home or holder) or nil end
	rec.lv=lv rec.shown=show end
RS:BindToRenderStep("ChunkLOD",Enum.RenderPriority.Camera.Value+1,function()
	local cam=workspace.CurrentCamera local cp=cam.CFrame.Position local look=cam.CFrame.LookVector
	local te,tl=plr:GetAttribute("TestEye"),plr:GetAttribute("TestLook") if te and tl then cp=te look=tl.Unit end
	local vp=cam.ViewportSize local half=math.atan(math.tan(math.rad(cam.FieldOfView/2))*math.sqrt(1+(vp.X/math.max(vp.Y,1))^2))
	local now=os.clock()
	for _,rec in pieces do
		local off=rec.pos-cp local dist=off.Magnitude local d=math.max(0,dist-rec.r)
		local ang=dist>rec.r and (math.acos(math.clamp(look:Dot(off/dist),-1,1))-math.asin(math.min(1,rec.r/dist))) or 0
		if ang<half+MARGIN or d<KEEP_NEAR then rec.lastSeen=now end
		local seen=now-rec.lastSeen<HIDE_AFTER
		local lv=0 for k,b in BAND do if d>b*((rec.lv>=k) and 0.92 or 1.08) then lv=k end end
		if lv>0 and rec.interior then seen=false lv=0
		elseif lv>0 and not rec.lod[lv] then seen=false lv=0 end
		put(rec,lv,seen) end
end)
local B=Instance.new("BindableFunction") B.Name="ChunkCount" B.Parent=plr
B.OnInvoke=function() local s={0,0,0,0,0} for _,r in pieces do if r.shown then s[r.lv+1]+=1 else s[5]+=1 end end return s end
