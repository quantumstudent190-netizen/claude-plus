workspace:SetAttribute("RL","run") task.spawn(function() local ok,r=pcall(function()
local ID=__ID__
local img=game:GetService("AssetService"):CreateEditableImageAsync(Content.fromAssetId(ID))
local buf=img:ReadPixelsBuffer(Vector2.zero,img.Size)
local function val(i) local o=i*4 return (buffer.readu8(buf,o)*65536+buffer.readu8(buf,o+1)*256+buffer.readu8(buf,o+2)-8388608)/100 end
local w=Instance.new("WedgePart") w.Size=Vector3.new(4,4,4) w.CFrame=CFrame.new(0,5000,0) w.Anchored=true w.Parent=workspace
local rp=RaycastParams.new() rp.FilterType=Enum.RaycastFilterType.Include rp.FilterDescendantsInstances={w}
local hp=workspace:Raycast(Vector3.new(0,5010,1.5),Vector3.new(0,-20,0),rp) local hn=workspace:Raycast(Vector3.new(0,5010,-1.5),Vector3.new(0,-20,0),rp)
local fix=(hp.Position.Y>hn.Position.Y) and 0 or math.pi w:Destroy()
local C=workspace.Course
local tfold=C.Tiles local tpl=tfold:FindFirstChild("Tile"):Clone() local newT=Instance.new("Folder") newT.Name="Tiles"
local old=C:FindFirstChild("Colliders") local cf=Instance.new("Folder") cf.Name="Colliders_new"
local n=val(0) local nb,nw,nt,nc=0,0,0,0 local routes={} local spots={} local K,D={},{} local batch=0 local sub=Instance.new("Folder")
for r=0,n-1 do local b=1+r*8 local t=val(b)
	if t==2 then local id,k=val(b+1),val(b+2) routes[id]=routes[id] or {} routes[id][k+1]=("%.2f,%.2f,%.2f"):format(val(b+3),val(b+4),val(b+5))
	elseif t==3 then spots[#spots+1]=("%.2f,%.2f,%.2f"):format(val(b+1),val(b+2),val(b+3))
	elseif t==4 then K[#K+1]=("%d,%.2f,%.2f,%.2f,%.1f,%.3f,%d"):format(val(b+1),val(b+2),val(b+3),val(b+4),val(b+5),val(b+6),val(b+7))
	elseif t==6 then D[#D+1]=("%d,%.2f,%.2f,%.2f,%.1f,%.2f"):format(val(b+1),val(b+2),val(b+3),val(b+4),val(b+5),val(b+6))
	elseif t==5 then local x0,x1,z0,z1=val(b+1),val(b+2),val(b+3),val(b+4)
		-- visible ground: no collision, top 0.06 below the ground plane so road edges never share its plane (no flicker)
		local p=tpl:Clone() p.Size=Vector3.new(x1-x0,1,z1-z0) p.CFrame=CFrame.new((x0+x1)/2,-0.56,(z0+z1)/2) p.CanCollide=false p.CanQuery=false p.Parent=newT nt+=1
	elseif t==7 then local x0,x1,z0,z1=val(b+1),val(b+2),val(b+3),val(b+4)
		-- the full ground as a see-through collider (you can still stand everywhere)
		local p=Instance.new("Part") p.Name="TileCol" p.Anchored=true p.Transparency=1 p.CastShadow=false p.CanTouch=false p.Locked=true
		p.Material=tpl.Material p.Size=Vector3.new(x1-x0,1,z1-z0) p.CFrame=CFrame.new((x0+x1)/2,-0.5,(z0+z1)/2) p.Parent=newT nc+=1
	elseif t==0 or t==1 then
		local p=Instance.new(t==0 and "Part" or "WedgePart")
		p.Size=Vector3.new(val(b+4),val(b+5),val(b+6))
		p.CFrame=CFrame.new(val(b+1),val(b+2),val(b+3))*CFrame.Angles(0,math.rad(val(b+7))+(t==1 and fix or 0),0)
		p.Anchored=true p.CanCollide=true p.CanQuery=true p.CanTouch=false p.CastShadow=false p.Transparency=1 p.Locked=true
		p.Name=t==0 and "Box" or "Ramp" p.Parent=sub if t==0 then nb+=1 else nw+=1 end
		batch+=1 if batch%1000==0 then for _,q in sub:GetChildren() do q.Parent=cf end task.wait() end
	end end
for _,q in sub:GetChildren() do q.Parent=cf end
cf.Parent=C if old then old:Destroy() end cf.Name="Colliders"
tfold:Destroy() newT.Parent=C
local rf=C:FindFirstChild("Routes") if rf then rf:Destroy() end rf=Instance.new("Folder") rf.Name="Routes"
local nr=0 for id,pts in routes do local sv=Instance.new("StringValue") sv.Name="R"..id sv.Value=table.concat(pts,";") sv.Parent=rf nr+=1 end rf.Parent=C
C.Spots.Value=table.concat(spots,";")
local nf=Instance.new("Folder") nf.Name="CityData"
local function emit(list,pre) local cur,sz,i={},0,0
 local function flush() if #cur==0 then return end i+=1 local m=Instance.new("ModuleScript") m.Name=pre..i m.Source="return [==["..table.concat(cur,";").."]==]" m.Parent=nf cur={} sz=0 end
 for _,s in list do if sz+#s>178000 then flush() end cur[#cur+1]=s sz+=#s+1 end flush() end
emit(K,"K") emit(D,"D") game.ReplicatedStorage.CityData:Destroy() nf.Parent=game.ReplicatedStorage
local pts={} for _,r in spots do local x,y,z=r:match("([^,]+),([^,]+),([^,]+)") pts[#pts+1]=Vector3.new(tonumber(x),tonumber(y),tonumber(z)) end
local out,keep={},{} local function far(p,g) for _,q in keep do local d=p-q if math.sqrt(d.X^2+(2*d.Y)^2+d.Z^2)<g then return false end end return true end
local block={} for _,rec in D do local f=rec:split(",") block[#block+1]=Vector3.new(tonumber(f[2]),tonumber(f[3]),tonumber(f[4])) end
for _,w in cf:GetChildren() do if w.Name=="Ramp" then block[#block+1]=w.Position end end
local function clear(p) for _,q in block do if math.abs(q.Y-p.Y)<6 and Vector2.new(q.X-p.X,q.Z-p.Z).Magnitude<4.5 then return false end end return true end
local dropped=0
local rng=Random.new(7) for i=#pts,2,-1 do local j=rng:NextInteger(1,i) pts[i],pts[j]=pts[j],pts[i] end
for _,p in pts do if not clear(p) then dropped+=1 elseif far(p,22) then keep[#keep+1]=p out[#out+1]=("%.2f,%.2f,%.2f,-1,"):format(p.X,p.Y,p.Z) end end
game.ReplicatedStorage.GhostSpots.Source="return [==["..table.concat(out,";").."]==]"
return ("records %d boxes %d wedges %d tiles %d tilecol %d routes %d spots %d kits %d doors %d ghostspots %d dropped %d"):format(n,nb,nw,nt,nc,nr,#spots,#K,#D,#out,dropped)
end) workspace:SetAttribute("RL",tostring(ok).." "..tostring(r)) end) return "started"