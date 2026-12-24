local SS=game.ServerStorage local V=workspace.Course.Visual local out={}
local TA,TB=Vector3.new(400,1,0),Vector3.new(0,1,400)
local names={"crown","ground0","ground1","ground2","ground3","under","waste","wall"}
local ok=true
for _,n in names do local m=SS:FindFirstChild("N_"..n)
 for _,d in m:GetDescendants() do if d:IsA("PackageLink") then d:Destroy() end end
 local A,B for _,d in m:GetDescendants() do if d:IsA("BasePart") then if d.Name:find("^MKA") then A=d elseif d.Name:find("^MKB") then B=d end end end
 local s=(TB-TA).Magnitude/(B.Position-A.Position).Magnitude m:ScaleTo(m:GetScale()*s)
 local d1=(B.Position-A.Position) local d2=(TB-TA)
 local ang=math.atan2(d2.X,d2.Z)-math.atan2(d1.X,d1.Z)
 m:PivotTo(CFrame.new(A.Position)*CFrame.Angles(0,ang,0)*CFrame.new(-A.Position)*m:GetPivot())
 m:PivotTo(m:GetPivot()+(TA-A.Position))
 local ea,eb=(A.Position-TA).Magnitude,(B.Position-TB).Magnitude if ea>0.01 or eb>0.01 then ok=false end
 out[#out+1]=string.format("%s %.3f %.3f",n,ea,eb)
 A:Destroy() B:Destroy()
 for _,p in m:GetDescendants() do if p:IsA("MeshPart") then local mat=p.Name:match("__([%w]+)__") p.Anchored=true p.CanCollide=false p.CanTouch=false p.CanQuery=false p.CollisionFidelity=Enum.CollisionFidelity.Box
   if mat=="Lamp" or mat=="Cloud" or mat=="Smog" then p.Material=Enum.Material.SmoothPlastic elseif mat=="GlassClear" then p.Material=Enum.Material.Glass p.Transparency=0.55
   elseif mat then pcall(function() p.Material=Enum.Material[mat] end) end
   if mat=="Cloud" then p.Color=Color3.fromRGB(236,238,240) elseif mat=="Smog" then p.Color=Color3.fromRGB(116,118,122) elseif mat=="Waste" then p.Color=Color3.fromRGB(163,162,165) else p.Color=Color3.new(1,1,1) end
   if p.Name:find("i__") or ({Glass=1,GlassClear=1,Neon=1,Lamp=1,Cloud=1,Smog=1})[mat] then p.CastShadow=false end end end
 task.wait()
end
if ok then local old={} for _,n in names do local o=V:FindFirstChild(n) if o then old[#old+1]=o end end for _,o in old do o.Parent=nil end
 for _,n in names do local m=SS["N_"..n] m.Name=n m.Parent=V task.wait() end
 for _,o in old do o:Destroy() end out[#out+1]="REPLACED "..#old end
return table.concat(out," | ")