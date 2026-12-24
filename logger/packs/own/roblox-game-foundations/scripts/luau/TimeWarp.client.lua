-- TimeWarp (LocalScript): personal slow motion for ONE player, then catch-up faster than real time.
-- Trigger: set LocalPlayer attribute "WarpHold" true/nil. Publishes "TimeK" (world speed) and "TimeLag" (seconds behind).
-- What it scales: every Sound/AudioPlayer PlaybackSpeed (skip ones tagged attribute OwnTime, e.g. your own wind that
-- your controller sets every frame -> multiply those by TimeK yourself), ParticleEmitter.TimeScale, every playing
-- AnimationTrack, other players' root CFrames (replayed from a 30 s history), plus a desaturating ColorCorrection.
-- Lessons: anything a script sets every frame must multiply by TimeK itself or it ignores the warp; clamp lag to the
-- stored history or back-to-back warps stack forever; own motion uses k^2 so the player stays inside the zone.
local Players,RS=game:GetService("Players"),game:GetService("RunService")
local plr=Players.LocalPlayer
local LOW,MAXK,KEEP=0.05,3.5,30
local k,lag=1,0
local base,setv={},{} setmetatable(base,{__mode="k"}) setmetatable(setv,{__mode="k"})
local sounds,emitters,animators={},{},{}
setmetatable(sounds,{__mode="k"}) setmetatable(emitters,{__mode="k"}) setmetatable(animators,{__mode="k"})
local function track(d)
	if d:IsA("Sound") or d:IsA("AudioPlayer") then sounds[d]=true
	elseif d:IsA("ParticleEmitter") then emitters[d]=true
	elseif d:IsA("Animator") then animators[d]=true end end
for _,root in {workspace,game:GetService("SoundService"),plr:WaitForChild("PlayerGui")} do
	for _,d in root:GetDescendants() do track(d) end root.DescendantAdded:Connect(track) end
local hist={} setmetatable(hist,{__mode="k"})
RS.Heartbeat:Connect(function() local now=os.clock()
	for _,p in Players:GetPlayers() do if p~=plr and p.Character then local h=p.Character:FindFirstChild("HumanoidRootPart")
		if h then local H=hist[h] if not H then H={} hist[h]=H end
			if not H.own or (H.own-h.CFrame.Position).Magnitude>1e-4 or #H==0 then H[#H+1]={now,h.CFrame} end
			while #H>2 and now-H[1][1]>KEEP do table.remove(H,1) end end end end end)
local function at(H,t) if #H==0 then return nil end if t<=H[1][1] then return H[1][2] end
	local lo,hi=1,#H if t>=H[hi][1] then return H[hi][2] end
	while hi-lo>1 do local m=(lo+hi)//2 if H[m][1]<=t then lo=m else hi=m end end
	local a,b=H[lo],H[hi] return a[2]:Lerp(b[2],(t-a[1])/math.max(b[1]-a[1],1e-6)) end
local function scaled(o,prop,mult,lo,hi)
	local v=o[prop] if setv[o]==nil or math.abs(v-setv[o])>1e-4 then base[o]=v end
	local nv=math.clamp(base[o]*mult,lo,hi) if math.abs(nv-v)>1e-4 then o[prop]=nv end setv[o]=nv end
local cc=Instance.new("ColorCorrectionEffect") cc.Name="TimeWarpTint" cc.Parent=game:GetService("Lighting")
local active=false
RS:BindToRenderStep("TimeWarp",Enum.RenderPriority.Last.Value+50,function(dt)
	local hold=plr:GetAttribute("WarpHold")
	if hold then k+=(LOW-k)*(1-math.exp(-dt*16))
	elseif lag>0.005 then k+=((1+math.min(MAXK-1,lag*1.3))-k)*(1-math.exp(-dt*7))
	else k+=(1-k)*(1-math.exp(-dt*8)) lag=0 end
	lag=math.clamp(lag+(1-k)*dt,0,KEEP-2)
	if math.abs(k-1)<1e-3 and lag==0 and not hold then if not active then return end k=1 end
	active=not (k==1 and lag==0)
	plr:SetAttribute("TimeK",k) plr:SetAttribute("TimeLag",lag)
	local own=k<1 and k^2 or 1 local ch=plr.Character if ch then ch:SetAttribute("SuperK",own) end
	for s in sounds do if s.Parent and not s:GetAttribute("OwnTime") then scaled(s,"PlaybackSpeed",k,0,20) end end
	for e in emitters do if e.Parent then scaled(e,"TimeScale",math.min(k,1),0,1) end end
	for a in animators do if a.Parent then local mine=ch and a:IsDescendantOf(ch)
		for _,t in a:GetPlayingAnimationTracks() do local m=mine and own or k
			if setv[t]==nil or math.abs(t.Speed-setv[t])>1e-3 then base[t]=t.Speed end
			local nv=base[t]*m if math.abs(nv-t.Speed)>1e-3 then t:AdjustSpeed(nv) end setv[t]=nv end end end
	if lag>0 then local now=os.clock() for h,H in hist do if h.Parent then local cf=at(H,now-lag) if cf then H.own=cf.Position h.CFrame=cf end end end end
	cc.Saturation=-0.45*math.clamp(1-k,0,1) cc.Contrast=0.12*math.clamp(1-k,0,1)
	if not active then plr:SetAttribute("TimeK",1) plr:SetAttribute("TimeLag",0) if ch then ch:SetAttribute("SuperK",1) end cc.Saturation=0 cc.Contrast=0 end
end)
